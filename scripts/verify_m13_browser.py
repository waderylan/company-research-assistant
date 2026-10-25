"""Inspect the frozen UI with actual HTTP, captured SSE replay and native cancellation."""

import argparse
import asyncio
import json
import hashlib
import sys
from pathlib import Path

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.source_collection import now, write_json


def parse_sse(text):
    events, kind = [], None
    for line in text.splitlines():
        if line.startswith("event: "):
            kind = line[7:]
        elif line.startswith("data: "):
            events.append({"type": kind, "data": json.loads(line[6:])})
    return events


async def ready(page, url, companies, years):
    await page.goto(url)
    await page.wait_for_function("document.getElementById('year').options.length > 0")
    await page.locator("#company").select_option(companies)
    await page.locator("#year").select_option(list(map(str, years)))


async def native(page, args):
    await ready(page, args.url, ["QCOM"], [2025])
    await page.set_extra_http_headers({"X-Evaluation-ID": "browser-gaap-native"})
    await page.locator("#question").fill("What was Qualcomm's FY2025 GAAP revenue? Cite the original source.")
    async with page.expect_response(lambda response: response.url.endswith("/api/chat"), timeout=240000) as pending:
        await page.locator("#ask").click()
    response = await pending.value
    events = parse_sse((await response.body()).decode())
    await page.wait_for_function("!document.getElementById('ask').disabled", timeout=240000)
    result = {"events": events, "status": await page.locator("#status").inner_text(),
              "answer": await page.locator("#answer").inner_text(), "agent_calls": await page.locator(".agent-call").count()}
    citations = page.locator("#answer a.citation")
    if not await citations.count():
        citations = page.locator("#answer a").filter(has_text="[F")
    if await citations.count():
        async with page.expect_response(lambda r: "/api/financial/observations/" in r.url) as inspected:
            await citations.first.click()
        result["inspection_http_status"] = (await inspected.value).status
        await page.wait_for_function("document.getElementById('passage').textContent.length > 0")
        result["inspection_characters"] = len(await page.locator("#passage").inner_text())
    await page.screenshot(path=str(args.output.with_suffix(".png")), full_page=True)
    await page.set_extra_http_headers({"X-Evaluation-ID": "browser-stop-native"})
    await page.locator("#question").fill("Using only filings, explain Qualcomm's FY2025 revenue drivers and the QCT and QTL distinction in detail.")
    await page.locator("#ask").click()
    await page.wait_for_function("document.querySelectorAll('.agent-call').length > 0")
    await page.wait_for_timeout(1500)
    await page.locator("#stop").click()
    await page.wait_for_function("!document.getElementById('ask').disabled")
    result["cancellation"] = {"status": await page.locator("#status").inner_text(),
                              "running_cards": await page.locator('.agent-call[data-status="running"]').count(),
                              "ask_enabled": await page.locator("#ask").is_enabled()}
    return result


async def replay(page, args):
    capture = json.loads(args.capture.read_text(encoding="utf-8"))
    results = []
    for row in capture["cases"]:
        if not row.get("events"):
            continue
        await ready(page, args.url, row.get("companies", ["QCOM"]), row.get("years", [2025]))
        frames = "".join("event: " + e["type"] + "\ndata: " + json.dumps(e["data"]) + "\n\n" for e in row["events"])
        async def fulfill(route):
            await route.fulfill(content_type="text/event-stream", body=frames)
        await page.route("**/api/chat", fulfill)
        await page.locator("#question").fill(row["question"])
        await page.locator("#ask").click()
        await page.wait_for_function("!document.getElementById('ask').disabled", timeout=30000)
        result = {"id": row["id"], "status": await page.locator("#status").inner_text(),
                  "agent_cards": await page.locator(".agent-call").count(), "inspections": [], "shared_tool_agents": [], "downloads": []}
        for call in await page.locator(".agent-call").all():
            await call.click()
            detail = await page.locator("#agent-details").inner_text()
            if "tavily-mcp" in detail:
                result["shared_tool_agents"].append(await call.locator(".agent-name").inner_text())
        for prefix in ("S", "F", "C", "W"):
            link = page.locator("#answer a").filter(has_text="[" + prefix).first
            if not await link.count():
                continue
            href = await link.get_attribute("href")
            sid = (await link.inner_text()).strip("[]")
            source = next(source for source in row["sources"] if source["source_id"] == sid)
            async with page.expect_response(lambda r: r.url.endswith(source["inspection_url"])) as pending:
                await link.click()
            response = await pending.value
            await response.body()
            await page.wait_for_timeout(50)
            result["inspections"].append({"prefix": prefix, "href": href,
                                           "http_status": response.status,
                                           "characters": len(await page.locator("#passage").inner_text())})
        for link in await page.locator("#artifacts nav a").all():
            async with page.expect_download() as pending:
                await link.click()
            downloaded = await pending.value
            path = await downloaded.path()
            body = Path(path).read_bytes()
            result["downloads"].append({"label": await link.inner_text(), "bytes": len(body),
                                         "sha256": hashlib.sha256(body).hexdigest(), "failure": await downloaded.failure()})
        await page.set_viewport_size({"width": 390, "height": 844})
        result["phone_overflow_pixels"] = await page.evaluate("Math.max(0, document.documentElement.scrollWidth-innerWidth)")
        await page.screenshot(path=str(args.output.parent / ("phone-" + row["id"] + ".png")), full_page=True)
        await page.set_viewport_size({"width": 1440, "height": 1000})
        await page.unroute("**/api/chat", fulfill)
        results.append(result)
    return results


async def run(args):
    args.output.parent.mkdir(parents=True, exist_ok=True)
    errors = []
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1440, "height": 1000})
        page.on("pageerror", lambda error: errors.append(str(error)))
        result = await replay(page, args) if args.capture else await native(page, args)
        await browser.close()
    report = {"checked_at": now(), "method": "Captured SSE browser replay; actual local source HTTP; no generation" if args.capture else
              "Actual native browser generation, financial inspection and Stop; separate from held-out suite", "results": result, "page_errors": errors}
    write_json(args.output, report)
    print(json.dumps({"output": str(args.output), "page_errors": errors, "replayed_cases": len(result) if isinstance(result, list) else None}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8096")
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    asyncio.run(run(parser.parse_args()))
