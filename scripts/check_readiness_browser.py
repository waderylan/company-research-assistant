"""Actual browser concurrency, cancellation and incremental-rendering checks."""
import argparse
import asyncio
import hashlib
import json
import re
import time
from pathlib import Path
from playwright.async_api import async_playwright


def frames(text):
    kind, result = '', []
    for line in text.splitlines():
        if line.startswith('event: '):
            kind = line[7:]
        elif line.startswith('data: '):
            result.append({'type': kind, 'data': json.loads(line[6:])})
    return result


async def ready(page, url, companies, years):
    await page.goto(url)
    await page.wait_for_function("document.getElementById('year').options.length > 0")
    await page.locator('#company').select_option(companies)
    await page.locator('#year').select_option(list(map(str, years)))


async def capture(browser, url, question, companies, years, *, page=None, profile=None):
    owned = page is None
    if owned:
        context = await browser.new_context()
        page = await context.new_page()
    errors, bad_assets = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('response', lambda r: bad_assets.append({'url': r.url, 'status': r.status}) if r.status >= 400 and '/static/' in r.url else None)
    if owned:
        await ready(page, url, companies, years)
    else:
        await page.locator('#company').select_option(companies)
        await page.locator('#year').select_option(list(map(str, years)))
    if profile:
        await page.locator('#generation-profile').select_option(profile)
    await page.evaluate("""() => {
      window.answerObserver?.disconnect();
      window.answerChanges = [];
      window.answerObserver = new MutationObserver(() => {const text=document.getElementById('answer').innerText;
        if (text) window.answerChanges.push({ms:performance.now(),length:text.length,askDisabled:document.getElementById('ask').disabled});
      });
      window.answerObserver.observe(document.getElementById('answer'), {childList:true,subtree:true,characterData:true});
    }""")
    await page.locator('#question').fill(question)
    start = time.perf_counter()
    async with page.expect_response(lambda r: r.url.endswith('/api/chat'), timeout=600000) as pending:
        await page.locator('#ask').click()
    response = await pending.value
    raw = (await response.body()).decode()
    await page.wait_for_function("!document.getElementById('ask').disabled", timeout=600000)
    result = {'request': {'question': question, 'companies': companies, 'years': years},
        'seconds': time.perf_counter()-start, 'http_status': response.status,
        'content_type': response.headers.get('content-type'), 'events': frames(raw),
        'answer': await page.locator('#answer').inner_text(), 'status': await page.locator('#status').inner_text(),
        'activity': await page.locator('#agent-activity').inner_text(),
        'render_changes': await page.evaluate('window.answerChanges'), 'errors': errors, 'bad_assets': bad_assets,
        'available_profiles': await page.locator('#generation-profile option').evaluate_all('(es)=>es.map(e=>({id:e.value,disabled:e.disabled}))'),
        'source_inspection': None}
    result['request']['generation_profile'] = await page.locator('#generation-profile').input_value()
    result['artifact_checks'] = []
    for event in result['events']:
        if event['type'] == 'artifacts':
            for link in event['data'].get('downloads', []):
                downloaded = await page.request.get(url + link['url'])
                body = await downloaded.body()
                result['artifact_checks'].append({**link, 'status': downloaded.status,
                    'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()})
    citation = page.locator('#answer a').filter(has_text=re.compile(r'^\[[SFCW]\d+\]$')).first
    if await citation.count():
        await citation.click()
        await page.wait_for_function("document.getElementById('passage').textContent.length > 0")
        result['source_inspection'] = {'citation': await citation.inner_text(), 'excerpt': (await page.locator('#passage').inner_text())[:1500]}
    if await page.locator('.agent-call').count():
        await page.locator('.agent-call').first.click()
        result['route_detail'] = await page.locator('#agent-details').inner_text()
    if owned:
        await context.close()
    return result


async def run(args):
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = {'url': args.url, 'evidence_kind': 'actual browser fetch/SSE, no intercepted chat responses'}
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        result['R1-G16'] = await asyncio.gather(
            capture(browser, args.url, 'With no web search, give AMD FY2024 and FY2025 consolidated GAAP revenue with citations.', ['AMD'], [2024,2025]),
            capture(browser, args.url, 'With no web search, give Qualcomm FY2024 and FY2025 consolidated GAAP operating income with citations.', ['QCOM'], [2024,2025]))
        args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
        page = await browser.new_page()
        await ready(page, args.url, ['NVDA'], [2025,2026])
        await page.locator('#question').fill('Compare the selected filings, calculate revenue growth, compare export-control risks, and research official updates through October 20, 2026.')
        await page.locator('#ask').click()
        await page.wait_for_function("document.querySelectorAll('.agent-call').length > 0", timeout=600000)
        await page.locator('#stop').click()
        await page.wait_for_function("!document.getElementById('ask').disabled")
        answer = await page.locator('#answer').inner_text()
        await page.wait_for_timeout(1000)
        result['R1-G17'] = {'status': await page.locator('#status').inner_text(), 'answer_stable_after_stop': answer == await page.locator('#answer').inner_text(),
            'new_request': await capture(browser, args.url, 'What can this system do?', ['QCOM'], [2025]),
            'cancelled_provider_cost': 'unknown; already-issued calls may have billed'}
        await page.close()
        args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
        result['R1-L14'] = await capture(browser, args.url, 'Prepare an AMD FY2025 business-and-risk briefing.', ['AMD'], [2025])
        await browser.close()
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(args.output), 'checks': list(result.keys())[2:]}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', required=True)
    parser.add_argument('--output', required=True, type=Path)
    asyncio.run(run(parser.parse_args()))
