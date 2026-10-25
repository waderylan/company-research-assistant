"""Measure the real UI paint and request-held engine warmup without generation."""

import argparse
import asyncio
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import httpx
from playwright.async_api import async_playwright


async def measure(base, repeats, output, early_question=False):
    rows = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True)
        try:
            for index in range(repeats):
                context = await browser.new_context()
                page = await context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error).replace(base, "[URL REDACTED]")))
                started_at = datetime.now(timezone.utc).isoformat()
                started = time.monotonic()
                response = await page.goto(base, wait_until="domcontentloaded", timeout=120000)
                visible = time.monotonic() - started
                early_status = await page.locator("#engine-status").inner_text()
                early_task = None
                if early_question and index == 0:
                    import supplemental_checks as checks
                    checks.BASE = base
                    early_task = asyncio.create_task(checks.capture("question_during_initialization", checks.MATCHED))
                await page.wait_for_function("document.documentElement.dataset.engineReady === 'true'", timeout=120000)
                ready = time.monotonic() - started
                await page.wait_for_function("document.querySelector('#generation-profile').dataset.ready && document.querySelector('#year').options.length")
                timing = await page.evaluate("""() => ({
                    navigation: performance.getEntriesByType('navigation').map(n => ({responseStart:n.responseStart, domContentLoaded:n.domContentLoadedEventEnd})),
                    paint: performance.getEntriesByType('paint').map(p => ({name:p.name, startTime:p.startTime})),
                    marks: performance.getEntriesByType('mark').map(p => ({name:p.name, startTime:p.startTime}))
                })""")
                state = await page.evaluate("fetch('/api/startup').then(r=>r.json())")
                assert response.status == 200 and state["status"] == "ready" and not errors
                row = {"sample": index + 1, "started_at": started_at, "http_status": response.status,
                       "domcontentloaded_seconds": round(visible, 4), "engine_ready_seconds": round(ready, 4),
                       "early_status": early_status, "startup": state, "timing_ms": timing,
                       "selected_profile": await page.locator("#generation-profile option:checked").inner_text(),
                       "page_errors": errors}
                if early_task is not None:
                    row["early_question"] = await early_task
                    assert row["early_question"]["status"] == 200 and not row["early_question"]["errors"]
                rows.append(row)
                output.write_text(json.dumps({"checked_at": datetime.now(timezone.utc).isoformat(), "browser": "Google Chrome",
                                              "base": "[URL REDACTED]", "samples": rows}, indent=2), encoding="utf-8")
                print(json.dumps({key: row[key] for key in ("sample", "http_status", "domcontentloaded_seconds", "engine_ready_seconds", "early_status", "startup")}), flush=True)
                await context.close()
        finally:
            await browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--early-question", action="store_true", help="send one real filing question while the first page initializes")
    args = parser.parse_args()
    base = "http://127.0.0.1:8127" if args.local else Path(".cloud-run-url").read_text().strip()
    sys.excepthook = lambda kind, error, tb: print("".join(traceback.format_exception(kind, error, tb)).replace(base, "[URL REDACTED]"), file=sys.stderr)
    asyncio.run(measure(base, args.repeats, args.output, args.early_question))
