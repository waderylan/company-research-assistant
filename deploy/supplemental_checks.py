"""Public SSE, simultaneous-request, warm/cold and artifact checks for M14."""

import argparse
import asyncio
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import httpx

BASE = Path(".cloud-run-url").read_text().strip()
sys.excepthook = lambda kind, error, tb: print("".join(traceback.format_exception(kind, error, tb)).replace(BASE, "[URL REDACTED]"), file=sys.stderr)
MATCHED = {"question": "What does AMD's FY2025 10-K/A amendment correct? Use only the local filing corpus; do not browse.",
           "companies": ["AMD"], "years": [2025], "generation_profile": "api"}


async def capture(identity, body, gate=None):
    if gate:
        await gate.wait()
    started = time.monotonic()
    started_at = datetime.now(timezone.utc).isoformat()
    first = None
    events, kind = [], None
    async with httpx.AsyncClient(timeout=900) as client:
        async with client.stream("POST", BASE + "/api/chat", json=body) as response:
            status = response.status_code
            if status != 200:
                await response.aread()
                row = {"id": identity, "body": body, "status": status, "started_at": started_at,
                       "total_seconds": round(time.monotonic()-started, 4), "ttft_seconds": None,
                       "events": [], "cost_usd": "0", "errors": [f"HTTP {status}"], "complete": None,
                       "detail": response.text[:1000].replace(BASE, "[URL REDACTED]")}
                print(json.dumps({k: row[k] for k in ("id", "status", "total_seconds", "errors")}), flush=True)
                return row
            async for line in response.aiter_lines():
                if line.startswith("event:"):
                    kind = line[6:].strip()
                elif line.startswith("data:") and kind:
                    event = {"type": kind, "data": json.loads(line[5:]), "elapsed_seconds": round(time.monotonic()-started, 4)}
                    events.append(event)
                    if kind == "token" and first is None:
                        first = event["elapsed_seconds"]
    usage = [e["data"] for e in events if e["type"] == "trace" and e["data"].get("node") == "provider_usage"]
    row = {"id": identity, "body": body, "status": status, "started_at": started_at, "total_seconds": round(time.monotonic()-started, 4),
           "ttft_seconds": first, "events": events,
           "cost_usd": str(sum((Decimal(e["cost_usd"]) for e in usage if e.get("cost_usd")), Decimal(0))),
           "errors": [e["data"] for e in events if e["type"] == "error"],
           "complete": next((e["data"] for e in reversed(events) if e["type"] == "complete"), None)}
    print(json.dumps({**{k: row[k] for k in ("id", "status", "total_seconds", "ttft_seconds", "cost_usd", "errors")},
                      "completion_status": (row["complete"] or {}).get("status")}), flush=True)
    return row


def paths(value):
    if isinstance(value, str):
        return {value} if value.startswith("/api/") else set()
    if isinstance(value, list):
        return set().union(*(paths(v) for v in value)) if value else set()
    if isinstance(value, dict):
        return paths(list(value.values()))
    return set()


async def main(options):
    if options.mode == "concurrent":
        questions = [("NVDA", "What limitation does NVIDIA's FY2026 10-K put on using customer billing location to infer where products are ultimately used? Use filings only; do not browse.", [2026]),
                     ("AMD", "What does AMD's FY2025 filing say about the purpose and expected benefits of acquiring ZT Systems? Use filings only; do not browse.", [2025]),
                     ("INTC", "How does Intel's FY2025 10-K describe the Arizona fab co-investment arrangement? Distinguish the partner's role from Intel's role. Use filings only; do not browse.", [2025]),
                     ("QCOM", "Does Qualcomm's FY2025 share repurchase program obligate it to buy a fixed number of shares? What conditions govern purchases? Use filings only; do not browse.", [2025])]
        gate = asyncio.Event()
        tasks = [asyncio.create_task(capture(company, {"question": question, "companies": [company], "years": years, "generation_profile": "api"}, gate)) for company, question, years in questions]
        began = time.monotonic()
        gate.set()
        rows = await asyncio.gather(*tasks)
        report = {"kind": "Four simultaneously released public HTTP requests; application semaphore admits two workers",
                  "batch_seconds": round(time.monotonic()-began, 4), "cases": rows}
    elif options.mode in ("artifacts", "live"):
        body = ({"question": "Show Qualcomm FY2024 and FY2025 revenue and calculate revenue growth. Use filings only; do not browse.", "companies": ["QCOM"], "years": [2024, 2025], "generation_profile": "api"}
                if options.mode == "artifacts" else
                {"question": "Using NVIDIA's FY2026 10-K, summarize its export-control exposure, check for an official company update, and separately summarize recent NVIDIA product announcements. Cite sources and dates.", "companies": ["NVDA"], "years": [2026], "generation_profile": "api"})
        row = await capture("quant_artifacts" if options.mode == "artifacts" else "shared_live_mcp", body)
        found, checked = paths(row["events"]), {}
        async with httpx.AsyncClient(timeout=90) as client:
            for _ in range(2):
                for path in sorted(found - checked.keys())[:30]:
                    async with client.stream("GET", BASE + path) as response:
                        checked[path] = {"status": response.status_code, "content_type": response.headers.get("content-type")}
                        if "application/json" in response.headers.get("content-type", ""):
                            await response.aread()
                            found.update(paths(response.json()))
                        else:
                            async for chunk in response.aiter_bytes():
                                checked[path]["first_chunk_bytes"] = len(chunk)
                                break
        report = {"cases": [row], "links": checked, "link_lifetime": "same instance across separate HTTP requests; not durable across restart"}
        options.output.write_text(json.dumps(report, indent=2).replace(BASE, "[URL REDACTED]"), encoding="utf-8")
        assert checked and all(check["status"] == 200 for check in checked.values())
        if options.mode == "artifacts":
            assert any(path.startswith("/api/analysis/") for path in checked), "No Quant artifact was produced"
        else:
            assert any(path.startswith("/api/live/") for path in checked), "No live snapshot was produced"
    else:
        rows = [await capture(f"{options.mode}_{i+1}", MATCHED) for i in range(3 if options.mode == "warm" else 1)]
        report = {"kind": options.mode, "cases": rows}
    options.output.write_text(json.dumps(report, indent=2).replace(BASE, "[URL REDACTED]"), encoding="utf-8")
    assert all(not row["errors"] and row["complete"] for row in report["cases"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("concurrent", "artifacts", "live", "warm", "cold"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    asyncio.run(main(parser.parse_args()))
