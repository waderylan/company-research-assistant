"""Capture preregistered local grader cases; judgments remain a separate review.

Browser replay verifies rendering of the actual API capture without paying twice.
No test-only routes or production answer substitutions are installed.
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

import httpx
from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.demo_support import capture_turn, wait_ready


async def run(args):
    cases = json.loads(args.cases.read_text(encoding="utf-8-sig"))["cases"]
    args.output.mkdir(parents=True, exist_ok=True)
    async with httpx.AsyncClient(base_url=args.url, timeout=600) as client:
        await wait_ready(client)
        response = await client.get('/api/runtime')
        response.raise_for_status()
        runtime = response.json()
        if not {'generation_profile', 'profiles', 'policy'} <= runtime.keys():
            raise RuntimeError('Endpoint is not the intended application runtime')
        (args.output / 'runtime.json').write_text(json.dumps(runtime, indent=2), encoding='utf-8')
        semaphore = asyncio.Semaphore(args.concurrency)
        async def capture(case):
            async with semaphore:
                await capture_one(case)

        async def capture_one(case):
            if case['kind'] != 'chat' or case['id'] in args.exclude:
                return
            target = args.output / (case['id'] + '.json')
            if target.exists():
                return
            request = {'question': case['prompt'], 'companies': case.get('companies') or ['QCOM'],
                       'years': case.get('years') or [2024, 2025], 'generation_profile': args.profile}
            try:
                row = await capture_turn(client, **request, include_events=True)
            except Exception as error:
                response = getattr(error, 'response', None)
                row = {'error': str(error), 'answer': '', 'events': [],
                       'http_status': response.status_code if response is not None else None,
                       'http_response': response.text if response is not None else None}
            row.update(id=case['id'], request=request, evidence_kind='actual local API', url=args.url,
                       prewritten_pass_condition=case['pass_condition'])
            traces = [e['data'] for e in row.get('events', []) if e['type'] == 'trace']
            row['trace_summary'] = {
                'agents': sorted({e.get('agent', '') for e in traces}),
                'routes': [e for e in traces if e.get('node') in ('provider_route', 'scope_tier', 'task_selection')],
                'tool_calls': [e for e in row.get('events', []) if e['type'] == 'tool' or e['type'] == 'trace' and e['data'].get('node') == 'live_mcp'],
                'cost_estimate': [e for e in traces if 'cost' in str(e.get('node', '')) or e.get('node') == 'provider_usage'],
            }
            row['source_checks'] = []
            checked = set()
            for source in row.get('sources', []):
                links = [source.get('inspection_url')]
                if source.get('document_id'):
                    links.append('/api/originals/' + source['document_id'])
                for link in links:
                    if not link or link in checked:
                        continue
                    checked.add(link)
                    inspected = await client.get(link)
                    row['source_checks'].append({'url': link, 'status': inspected.status_code,
                        'bytes': len(inspected.content), 'content_type': inspected.headers.get('content-type')})
            target.write_text(json.dumps(row, indent=2), encoding='utf-8')
            print(case['id'], row.get('seconds'), (row.get('terminal') or {}).get('data', {}).get('status'), flush=True)
        await asyncio.gather(*(capture(case) for case in cases))
    if args.browser:
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            for case in cases:
                source = args.output / (case['id'] + '.json')
                if case['kind'] != 'chat' or case['id'] in args.exclude or not source.exists():
                    continue
                row = json.loads(source.read_text(encoding='utf-8'))
                await page.goto(args.url)
                await page.wait_for_function("document.getElementById('year').options.length > 0")
                await page.locator('#company').select_option(row['request']['companies'])
                available = await page.locator('#year option').evaluate_all('(es)=>es.map(e=>e.value)')
                requested = list(map(str, row['request']['years']))
                selectable = [y for y in requested if y in available]
                if selectable:
                    await page.locator('#year').select_option(selectable)
                selection = {'requested_years': requested, 'available_years': available,
                    'unavailable_years': [y for y in requested if y not in available],
                    'note': 'API capture retains exact requested years; replay verifies response rendering only'}
                frames = ''.join('event: '+e['type']+'\ndata: '+json.dumps(e['data'])+'\n\n' for e in row['events'])
                async def replay(route):
                    if row.get('http_status', 200) >= 400:
                        await route.fulfill(status=row['http_status'], content_type='application/json', body=row['http_response'])
                    else:
                        await route.fulfill(content_type='text/event-stream', body=frames)
                await page.route('**/api/chat', replay)
                await page.locator('#question').fill(case['prompt'])
                validation = await page.locator('#question').evaluate('(e) => ({valid:e.checkValidity(), message:e.validationMessage})')
                if not validation['valid']:
                    row['browser_replay'] = {'evidence_kind': 'actual browser input validation', 'validation': validation,
                        'ask_enabled': await page.locator('#ask').is_enabled(), 'errors': list(errors)}
                    source.write_text(json.dumps(row, indent=2), encoding='utf-8')
                    await page.unroute('**/api/chat', replay)
                    continue
                await page.locator('#ask').click()
                await page.wait_for_function("!document.getElementById('ask').disabled", timeout=30000)
                row['browser_replay'] = {'answer': await page.locator('#answer').inner_text(),
                    'status': await page.locator('#status').inner_text(), 'errors': list(errors),
                    'year_selection': selection,
                    'activity': await page.locator('#agent-activity').inner_text(),
                    'evidence_kind': 'actual API frames replayed in browser; no additional generation'}
                source.write_text(json.dumps(row, indent=2), encoding='utf-8')
                await page.unroute('**/api/chat', replay)
            await browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases', type=Path, required=True)
    parser.add_argument('--url', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--profile', choices=['codex', 'api'], default='codex')
    parser.add_argument('--browser', action='store_true')
    parser.add_argument('--exclude', nargs='*', default=[], help='Cases executed by a separate sequence/browser specification')
    parser.add_argument('--concurrency', type=int, choices=[1, 2], default=2)
    asyncio.run(run(parser.parse_args()))
