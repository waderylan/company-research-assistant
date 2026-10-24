"""Run the production grounding reviewer on saved answers, without new retrieval.

This is a targeted diagnostic, never an end-to-end case pass or held-out score.
"""
import argparse
import asyncio
import json
import sys
import time
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.claim_grounding import review_grounding, answer_units, trusted_request_context
from src.generation import stream
from src.generation_context import RoutingContext


async def run(args):
    args.output.mkdir(parents=True,exist_ok=True)
    for capture in args.capture:
        row=json.loads(capture.read_text(encoding='utf-8'))
        sources={s['source_id']:s for s in row['sources']}
        events=[]
        request=row.get('request', {})
        context=RoutingContext(activity_id='grounding',phase='grounding',
            companies=len(request.get('companies',[])) or 1,years=len(request.get('years',[])) or 1,
            output='grounding_large' if len(answer_units(row['answer']))>30 else 'grounding')
        started=time.perf_counter()
        result=await review_grounding(row['question'],row['answer'],sources,partial(stream,profile='api'),events.append,routing_context=context,trusted_context=trusted_request_context(sources))
        result.update(id=row['id'],seconds=time.perf_counter()-started,events=events,
            evidence_kind='actual hosted grounding over saved answer/evidence; no new retrieval; not an end-to-end pass')
        (args.output/(row['id']+'.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
        print(row['id'],len(result['removed_units']),result['errors'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture',type=Path,nargs='+',required=True)
    parser.add_argument('--output',type=Path,required=True)
    asyncio.run(run(parser.parse_args()))
