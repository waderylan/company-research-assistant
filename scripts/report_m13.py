"""Build mechanical full-application summaries separately from semantic adjudication."""

import argparse
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.report_ragas import distribution
from src.source_collection import digest, now, write_json


def summarize(path):
    capture = json.loads(path.read_text(encoding="utf-8"))
    rows, all_bundles, usage, calls = [], {}, [], []
    for row in capture["cases"]:
        measurement = row.get("measurements", {})
        traces = [e["data"] for e in row.get("trace", []) if isinstance(e["data"], dict)]
        terminal = (row.get("terminal") or {}).get("data", {})
        usage.extend(row.get("provider_usage", []))
        calls.extend(row.get("live_calls", []))
        all_bundles.update(row.get("bundles", {}))
        inspections = row.get("inspections", [])
        timing_available = "generation" in measurement and "retrieval" in measurement
        result = {"id": row["id"], "question": row.get("question"), "companies": row.get("companies"), "years": row.get("years"),
                  "status": terminal.get("status", "missing"), "answer": row["answer"],
                  "coverage_checked": terminal.get("coverage_checked", False), "missing_outputs": terminal.get("missing_outputs", []),
                  "seconds": row.get("seconds"), "answer_ttft_seconds": row.get("answer_token_ttft_seconds"),
                  "retrieval_seconds": sum(t["seconds"] for t in measurement["retrieval"]) if timing_available else None,
                  "model_wait_seconds": sum(t["model_wait_seconds"] for t in measurement["generation"]) if timing_available else None,
                  "model_stream_seconds": sum(t["seconds"] for t in measurement["generation"]) if timing_available else None,
                  "model_tool_seconds": sum(t["tool_seconds"] for t in measurement["generation"]) if timing_available else None,
                  "retrieval_operations": len(measurement.get("retrieval", [])), "generation_invocations": len(measurement.get("generation", [])),
                  "activity_agents": [e["data"]["agent"] for e in row.get("events", []) if e["type"] == "activity" and e["data"]["status"] == "running"],
                  "sources": len(row.get("sources", [])), "source_inspections": len(inspections),
                  "source_failures": sum(not i["passed"] for i in inspections),
                  "source_kinds": dict(Counter(s.get("kind", "unknown") for s in row.get("sources", []))),
                  "bundles": row.get("bundles", {}), "live_calls": row.get("live_calls", []),
                  "provider_routes": [t for t in traces if t.get("node") == "provider_route"],
                  "provider_usage": row.get("provider_usage", []), "error_type": row.get("error_type"),
                  "inspection_error_type": row.get("inspection_error_type"), "runtime_unchanged": row["runtime_unchanged"]}
        rows.append(result)
    totals = defaultdict(lambda: {"rounds": 0, "prompt_tokens": 0, "completion_tokens": 0, "unknown_cost_rounds": 0, "cost_usd": Decimal(0)})
    for item in usage:
        total = totals[item["provider"]]
        total["rounds"] += 1
        tokens = item.get("usage") or {}
        total["prompt_tokens"] += tokens.get("prompt_tokens") or 0
        total["completion_tokens"] += tokens.get("completion_tokens") or 0
        if item.get("cost_usd") is None:
            total["unknown_cost_rounds"] += 1
        else:
            total["cost_usd"] += Decimal(item["cost_usd"])
    for total in totals.values():
        total["cost_usd"] = str(total["cost_usd"])
    return {"capture_sha256": digest(path.read_bytes()), "dataset_sha256": capture["dataset_sha256"],
            "profile": capture["profile"], "concurrency": capture["concurrency"], "n": len(rows),
            "statuses": dict(Counter(row["status"] for row in rows)), "rows": rows,
            "source_inspections": sum(row["source_inspections"] for row in rows), "source_failures": sum(row["source_failures"] for row in rows),
            "bundles": all_bundles, "replayed_calculations": sum(b.get("calculations", 0) for b in all_bundles.values()),
            "timing": {field: distribution([row[field] for row in rows]) for field in
                       ("seconds", "answer_ttft_seconds", "retrieval_seconds", "model_wait_seconds", "model_stream_seconds", "model_tool_seconds")},
            "live_calls": len(calls), "live_by_agent": dict(Counter(c["agent"] for c in calls)),
            "live_outcomes": dict(Counter(c.get("outcome", "unknown") for c in calls)),
            "estimated_tavily_credits": 2 * sum(not c.get("cache") and c.get("outcome") in ("returned", "provider_error", "transport_failure") for c in calls),
            "provider_usage": dict(totals), "all_runtime_unchanged": all(row["runtime_unchanged"] for row in rows)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = {"checked_at": now(), "kind": "Mechanical snapshot results; source provenance and status are not semantic accuracy",
              "cohorts": [summarize(path) for path in args.capture]}
    write_json(args.output, report)
    fields = ("id", "status", "seconds", "answer_ttft_seconds", "retrieval_seconds", "model_wait_seconds", "sources", "source_failures")
    with args.output.with_suffix(".csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=("profile", *fields)); writer.writeheader()
        for cohort in report["cohorts"]:
            writer.writerows({"profile": cohort["profile"], **{field: row[field] for field in fields}} for row in cohort["rows"])
    print(json.dumps([{key: cohort[key] for key in ("profile", "n", "statuses", "source_inspections", "source_failures", "replayed_calculations", "live_by_agent", "estimated_tavily_credits", "provider_usage")} for cohort in report["cohorts"]]))
