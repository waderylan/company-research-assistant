"""Preserve compact grader observations; pass/fail decisions are authored separately."""
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path


def observation(path):
    raw = path.read_bytes()
    row = json.loads(raw)
    traces = [e['data'] for e in row.get('events', []) if e['type'] == 'trace']
    routes = [x for x in traces if x.get('node') == 'provider_route']
    usage = [x for x in traces if x.get('node') == 'provider_usage']
    web = [x for x in traces if x.get('node') == 'live_mcp']
    cost = sum((Decimal(x['cost_usd']) for x in usage if x.get('cost_usd') is not None), Decimal(0))
    credits = 2 * sum(not x.get('cache') and x.get('outcome') in ('returned','provider_error','transport_failure') for x in web)
    return {'id': row['id'], 'request': row.get('request'), 'response': row.get('answer'),
        'http_status': row.get('http_status', 200), 'http_response': row.get('http_response'),
        'terminal': row.get('terminal'), 'latency_seconds': row.get('seconds'),
        'answer_ttft_seconds': row.get('answer_token_ttft_seconds'),
        'trace_summary': {'agents': sorted({x.get('agent','') for x in traces}),
            'routes': routes, 'scope': [x for x in traces if x.get('node') in ('scope_tier','task_selection','request_understanding','planner_failure')],
            'tool_calls': [e['data'] for e in row.get('events', []) if e['type'] == 'tool'],
            'live_mcp': web, 'coverage': [x for x in traces if x.get('node') == 'answer_coverage']},
        'cost_estimate': {'generation_usd': str(cost) if usage else None,
            'basis': 'reported provider token usage; excludes subscription, cloud and unreported failed attempts',
            'unknown_usage_rounds': sum(x.get('cost_usd') is None for x in usage),
            'unreported_attempts': len({(x.get('invocation_id'),x.get('round'),x.get('provider')) for x in routes} - {(x.get('invocation_id'),x.get('round'),x.get('provider')) for x in usage}),
            'tavily_estimated_credits': credits},
        'sources': [{k:s.get(k) for k in ('source_id','company','fiscal_year','kind','inspection_url','document_id','chunk_id','text_sha256','source_tier','published_date','snapshot_id','value','unit','formula')} for s in row.get('sources',[])],
        'source_checks': row.get('source_checks'), 'browser': row.get('browser_replay'),
        'raw_capture_sha256': hashlib.sha256(raw).hexdigest(),
        'raw_capture_local_path': str(path), 'prewritten_pass_condition': row.get('prewritten_pass_condition')}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--mode',required=True,help='Actual generation/acquisition configuration')
    args=parser.parse_args()
    if (args.input/'INVALID-EVIDENCE.json').exists():
        raise ValueError('Invalid endpoint captures cannot be counted as application evidence')
    rows=[observation(p) for p in sorted(args.input.glob('R*-*.json'))]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps({'mode':args.mode,'observations':rows,
        'counts':{'captured':len(rows),'tavily_estimated_credits':sum(r['cost_estimate']['tavily_estimated_credits'] for r in rows)}} ,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(args.output),'captured':len(rows)}))
