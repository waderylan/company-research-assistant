"""Bounded public regression checks after the UI-first startup release."""

import asyncio
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import httpx

import supplemental_checks as checks


async def main():
    rows = []
    requests = [
        ("filing", checks.MATCHED),
        ("greeting", {"question": "hello", "generation_profile": "api"}),
        ("quant", {"question": "Show Qualcomm FY2024 and FY2025 revenue and calculate revenue growth. Use filings only; do not browse.",
                   "companies": ["QCOM"], "years": [2024, 2025], "generation_profile": "api"}),
        ("live", {"question": "Summarize recent NVIDIA product announcements using web sources. Give source dates.",
                  "companies": ["NVDA"], "years": [2026], "generation_profile": "api"}),
    ]
    output = Path("artifacts/m14/startup-public-acceptance.json")
    for identity, body in requests:
        row = await checks.capture(identity, body)
        rows.append(row)
        output.write_text(json.dumps({"checked_at": datetime.now(timezone.utc).isoformat(), "cases": rows}, indent=2), encoding="utf-8")
        assert row["status"] == 200 and not row["errors"] and row["complete"], identity
    gate = asyncio.Event()
    tasks = [asyncio.create_task(checks.capture("concurrent_" + company,
             {"question": f"What does {company}'s FY{year} annual filing say about its business? Cite filing evidence only; do not browse.",
              "companies": [company], "years": [year], "generation_profile": "api"}, gate))
             for company, year in (("AMD", 2025), ("NVDA", 2026), ("INTC", 2025), ("QCOM", 2025))]
    began = asyncio.get_running_loop().time()
    gate.set()
    simultaneous = await asyncio.gather(*tasks)
    concurrent_seconds = asyncio.get_running_loop().time() - began
    rows += simultaneous
    links = {}
    found = checks.paths([row["events"] for row in rows])
    async with httpx.AsyncClient(timeout=90) as client:
        for _ in range(2):
            for path in sorted(found - links.keys()):
                response = await client.get(checks.BASE + path)
                links[path] = response.status_code
                if response.status_code == 200 and "application/json" in response.headers.get("content-type", ""):
                    found.update(checks.paths(response.json()))
        startup = (await client.get(checks.BASE + "/api/startup")).json()
        measurement_status = (await client.get(checks.BASE + "/_m14/runtime")).status_code
    report = {"checked_at": datetime.now(timezone.utc).isoformat(), "base": "[URL REDACTED]", "cases": rows,
              "concurrent_batch_seconds": round(concurrent_seconds, 4), "links": links,
              "startup": startup, "measurement_endpoint_status": measurement_status}
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    assert all(row["status"] == 200 and not row["errors"] and row["complete"] for row in simultaneous)
    assert all(status == 200 for status in links.values())
    assert startup["status"] == "ready" and startup["attempts"] == 1 and measurement_status == 404
    assert any(e["type"] == "trace" and e["data"].get("node") == "live_mcp" for e in rows[3]["events"])
    print(json.dumps({"cases": len(rows), "links_checked": len(links), "concurrent_batch_seconds": report["concurrent_batch_seconds"], "startup": startup}), flush=True)


if __name__ == "__main__":
    sys.excepthook = lambda kind, error, tb: print("".join(traceback.format_exception(kind, error, tb)).replace(checks.BASE, "[URL REDACTED]"), file=sys.stderr)
    asyncio.run(main())
