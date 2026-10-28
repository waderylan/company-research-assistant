"""Verify the public service in installed Google Chrome, including cancellation."""

import asyncio
import argparse
import json
import sys
import traceback
from pathlib import Path

from playwright.async_api import async_playwright


async def main(output=Path("artifacts/m14"), headless=False, base=None):
    base = base or Path(".cloud-run-url").read_text().strip()
    output.mkdir(parents=True, exist_ok=True)
    errors, responses = [], []
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=headless)
        page = await browser.new_page(viewport={"width": 1440, "height": 1100})
        page.on("pageerror", lambda error: errors.append(str(error).replace(base, "[URL REDACTED]")))
        page.on("response", lambda response: responses.append(response) if response.url.endswith("/api/chat") else None)
        response = await page.goto(base, wait_until="networkidle")
        assert response.status == 200
        await page.wait_for_function("document.querySelector('#year').options.length > 0")
        await page.locator("#advanced-scope summary").click()
        await page.locator("#company").select_option(["AMD"])
        await page.locator("#year").select_option(["2025"])
        await page.locator("#question").fill("What does AMD's FY2025 10-K/A amendment correct? Use only the local filing corpus; do not browse.")
        await page.locator("#ask").click()
        await page.wait_for_function("!document.querySelector('#ask').disabled", timeout=300000)
        assert await page.locator("#answer").inner_text()
        cards = await page.locator(".agent-call").all_text_contents()
        models = await page.locator(".agent-call .agent-model").all_text_contents()
        assert cards and len(models) == len(cards) and all(models)
        summary = await page.locator("#routing-summary").inner_text()
        assert summary
        await page.locator("#timeline summary").click()
        assert await page.locator(".timeline-bar").count() > 0
        sources = page.locator("#sources button")
        assert await sources.count() > 0
        await sources.first.click()
        await page.wait_for_function("document.querySelector('#passage').textContent.trim().length > 0")
        await page.locator(".agent-call").first.click()
        assert await page.locator("#agent-details").is_visible()
        await page.screenshot(path=str(output / "chrome-public.png"), full_page=True)
        # Consume the actual network SSE bytes, not a fixture replay.
        raw = (await responses[0].body()).decode()
        events = []
        for block in raw.split("\n\n"):
            lines = block.splitlines()
            kind = next((line[6:].strip() for line in lines if line.startswith("event:")), None)
            data = next((json.loads(line[5:]) for line in lines if line.startswith("data:")), None)
            if kind:
                events.append({"type": kind, "data": data})
        kinds = [event["type"] for event in events]
        assert kinds.index("token") < kinds.index("answer") < kinds.index("complete")
        nodes = [(i, event["data"].get("node")) for i, event in enumerate(events) if event["type"] == "trace"]
        assert next(i for i, n in nodes if n == "provider_route") < next(i for i, n in nodes if n == "provider_usage")
        (output / "browser-sse.json").write_text(json.dumps(events, indent=2), encoding="utf-8")
        await page.locator("#question").fill("Compare AMD's FY2024 and FY2025 revenue and explain the change using filings only. Do not browse.")
        await page.locator("#year").select_option(["2024", "2025"])
        await page.locator("#ask").click()
        await page.locator("#stop").wait_for(state="visible")
        await page.wait_for_function("!document.querySelector('#stop').disabled")
        await page.wait_for_timeout(1000)
        await page.locator("#stop").click()
        await page.wait_for_function("document.querySelector('#status').textContent === 'Stopped'", timeout=10000)
        assert await page.locator("#ask").is_enabled()
        result = {"browser": "installed Google Chrome", "root_status": response.status,
                  "cards": cards, "models": models, "routing_summary": summary,
                  "timeline": True, "citation_inspection": True, "stop": True,
                  "sse_events": len(events), "sse_order": "route before usage; token before answer before complete",
                  "trace_nodes": sorted({n for _, n in nodes if n}), "page_errors": errors}
        (output / "browser.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
        assert not errors
        print(json.dumps(result, indent=2))
        await browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--base-url", help="Override the ignored .cloud-run-url file")
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/m14"))
    args = parser.parse_args()
    base = args.base_url or Path(".cloud-run-url").read_text().strip()
    sys.excepthook = lambda kind, error, tb: print("".join(traceback.format_exception(kind, error, tb)).replace(
        base, "[URL REDACTED]"), file=sys.stderr)
    asyncio.run(main(args.output_dir, args.headless, base))
