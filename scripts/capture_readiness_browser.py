"""Capture actual browser SSE from preregistered request specifications."""
import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.async_api import async_playwright
from scripts.check_readiness_browser import capture, ready


async def run(args):
    specs = json.loads(args.spec.read_text(encoding='utf-8'))
    args.output.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for spec in specs:
            target = args.output / (spec['id'] + '.json')
            if target.exists():
                continue
            async def request(row, page=None):
                return await capture(browser, args.url, row['question'], row['companies'], row['years'], page=page, profile=row.get('generation_profile'))
            if spec.get('sequence'):
                context = await browser.new_context()
                page = await context.new_page()
                first = spec['requests'][0]
                await ready(page, args.url, first['companies'], first['years'])
                rows = [await request(row, page) for row in spec['requests']]
                await context.close()
            elif spec.get('concurrent'):
                rows = await asyncio.gather(*(request(r) for r in spec['requests']))
            else:
                rows = [await request(r) for r in spec['requests']]
            target.write_text(json.dumps({'id': spec['id'], 'url': args.url,
                'evidence_kind': 'actual browser network fetch/SSE, no intercepted responses',
                'concurrent': spec.get('concurrent', False), 'sequence': spec.get('sequence', False),
                'captures': rows}, indent=2), encoding='utf-8')
            print(spec['id'], [r['status'] for r in rows], flush=True)
        await browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spec', type=Path, required=True)
    parser.add_argument('--url', required=True)
    parser.add_argument('--output', type=Path, required=True)
    asyncio.run(run(parser.parse_args()))
