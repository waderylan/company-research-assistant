"""Compare two deployed API runtimes with identical filings-only requests."""
import argparse
import asyncio
import json
import time
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import httpx


TIMING = [
    ("amendment", "What does AMD's FY2025 10-K/A amendment correct? Use only the local filing corpus; do not browse.", ["AMD"], [2025]),
    ("revenue", "Show Qualcomm FY2025 annual revenue, using filings only; do not browse.", ["QCOM"], [2025]),
]
QUALITY = [
    ("sparse-table", "Show AMD FY2025 revenue and current liabilities, using annual filings only; do not browse.", ["AMD"], [2025]),
    ("paired-quotes", "Compare one material change in Intel's FY2024 and FY2025 annual risk disclosures. Quote both versions. Use filings only; do not browse.", ["INTC"], [2024, 2025]),
    ("checked-growth", "Report NVIDIA FY2024 and FY2025 revenue and calculate FY2025 revenue growth. Use annual filings only; do not browse.", ["NVDA"], [2024, 2025]),
]


async def capture(base, body):
    start = time.monotonic()
    started_at = datetime.now(timezone.utc).isoformat()
    events, kind = [], None
    async with httpx.AsyncClient(timeout=900) as client:
        async with client.stream("POST", base.rstrip("/") + "/api/chat", json=body) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("event:"):
                    kind = line[6:].strip()
                elif line.startswith("data:") and kind:
                    events.append({"type": kind, "data": json.loads(line[5:]),
                                   "elapsed_seconds": round(time.monotonic() - start, 4)})
    usage = [e["data"] for e in events if e["type"] == "trace" and e["data"].get("node") == "provider_usage"]
    return {"body": body, "status": response.status_code, "started_at": started_at,
            "total_seconds": round(time.monotonic() - start, 4),
            "ttft_seconds": next((e["elapsed_seconds"] for e in events if e["type"] == "token"), None),
            "events": events,
            "cost_usd": str(sum((Decimal(e["cost_usd"]) for e in usage if e.get("cost_usd")), Decimal(0))),
            "errors": [e["data"] for e in events if e["type"] == "error"],
            "complete": next((e["data"] for e in reversed(events) if e["type"] == "complete"), None)}


async def main(args):
    if args.output.exists():
        raise FileExistsError("Choose a new output path to preserve existing measurements")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    async def run(target, case, phase, repeat=None):
        name, question, companies, years = case
        row = await capture(getattr(args, target + "_url"), {
            "question": question, "companies": companies, "years": years, "generation_profile": "api"})
        row.update(id=f"{target}-{name}" + (f"-{repeat}" if repeat is not None else ""),
                   target=target, workload=name, phase=phase, repeat=repeat)
        rows.append(row)
        args.output.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        print(json.dumps({k: row[k] for k in ("id", "ttft_seconds", "total_seconds", "cost_usd", "errors")}), flush=True)
        if row["errors"] or row["complete"] is None:
            raise RuntimeError("Inspect the captured failure before continuing")
        if any(e["type"] == "trace" and e["data"].get("node") == "live_mcp" for e in row["events"]):
            raise RuntimeError("Unexpected web acquisition in a filings-only case")
    for case in TIMING:
        for repeat in range(args.repeats + 1):
            for target in (("baseline", "candidate") if repeat % 2 == 0 else ("candidate", "baseline")):
                await run(target, case, "timing", repeat)
    for case in QUALITY:
        for target in ("baseline", "candidate"):
            await run(target, case, "quality")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-url", required=True)
    parser.add_argument("--candidate-url", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, choices=range(1, 11), default=3,
                        help="Warm repeats after each target's first request (default: 3)")
    asyncio.run(main(parser.parse_args()))
