"""One-shot frozen whole-application capture; references never enter generation."""

import argparse
import asyncio
import json
import sys
import time
from collections import Counter
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.compare_risk_live import runtime_hashes
from scripts.demo_support import capture_turn, wait_ready
from src.analysis_artifacts import ArtifactStore
from src.live_mcp import sanitized
from src.quant_analysis import run_isolated, validate_results
from src.source_collection import digest, now, write_json


async def inspect_evidence(client, sources):
    checks, bundles = [], {}
    for source in sources:
        endpoint = source.get("inspection_url")
        if not endpoint:
            checks.append({"source_id": source.get("source_id"), "passed": False, "error": "missing inspection URL"})
            continue
        start = time.perf_counter()
        response = await client.get(endpoint)
        mismatches = []
        body = response.json() if response.status_code == 200 else {}
        for key in ("value", "unit", "company", "fiscal_year", "fiscal_start", "fiscal_end", "period", "basis",
                    "currency", "formula", "source_ids", "inputs", "chunk_id", "text_sha256"):
            if key in source and key in body and source[key] != body[key]:
                mismatches.append(key)
        checks.append({"source_id": source["source_id"], "inspection_url": endpoint,
                       "status": response.status_code, "mismatches": mismatches,
                       "body_sha256": digest(response.content), "body": body,
                       "seconds": time.perf_counter() - start,
                       "passed": response.status_code == 200 and not mismatches})
        bundle_id = source.get("bundle_id")
        if bundle_id and bundle_id not in bundles:
            try:
                store = ArtifactStore()
                bundle = store.load(bundle_id)
                for name in bundle["files"]:
                    store.file(bundle_id, name)
                scenario = next((r["scenario"] for r in bundle["calculations"] if r.get("scenario")), None)
                actual = validate_results(run_isolated(bundle["code"], bundle["sources"]), bundle["sources"], scenario=scenario)
                bundles[bundle_id] = {"passed": actual == bundle["calculations"], "calculations": len(actual),
                                      "chart_series": bundle.get("chart_series"), "files": list(bundle["files"])}
            except Exception as error:
                bundles[bundle_id] = {"passed": False, "error_type": type(error).__name__}
    return checks, bundles


async def run(args):
    dataset_bytes = args.dataset.read_bytes()
    dataset = json.loads(dataset_bytes)
    cases = dataset["cases"] if isinstance(dataset, dict) else dataset
    if args.case:
        cases = [case for case in cases if case["id"] in args.case]
    if not cases or len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Require nonempty uniquely identified cases")
    frozen = runtime_hashes()
    report = {"checked_at": now(), "dataset_sha256": digest(dataset_bytes), "runtime_hashes": frozen,
              "method": "Frozen full FastAPI/SSE application; actual selected generation and live Tavily/cache. Not Cloud Run or RAGAS.",
              "profile": args.profile, "concurrency": args.concurrency, "cases": [], "selected_ids": [case["id"] for case in cases]}
    if args.resume and args.output.exists():
        old = json.loads(args.output.read_text(encoding="utf-8"))
        if any(old[key] != report[key] for key in ("dataset_sha256", "runtime_hashes", "profile", "concurrency", "selected_ids")):
            raise ValueError("Cannot resume changed dataset, runtime, profile or selection")
        report = old
    done = {row["id"] for row in report["cases"]}
    limit = asyncio.Semaphore(args.concurrency)
    async with httpx.AsyncClient(base_url=args.url, timeout=900) as client:
        await wait_ready(client)
        report["runtime"] = (await client.get("/api/runtime")).json()

        async def capture(case):
            if case["id"] in done:
                return
            async with limit:
                assert runtime_hashes() == frozen, "Runtime changed before capture"
                identity = args.profile + "-" + case["id"]
                try:
                    result = await capture_turn(client, case["question"], case["companies"], case["years"],
                                                generation_profile=args.profile, include_events=True,
                                                headers={"X-Evaluation-ID": identity})
                except Exception as error:
                    result = {"error_type": type(error).__name__, "answer": "", "terminal": None, "sources": []}
                try:
                    result["measurements"] = (await client.get("/__evaluation/timing/" + identity)).json()
                    result["inspections"], result["bundles"] = await inspect_evidence(client, result["sources"])
                except Exception as error:
                    result["inspection_error_type"] = type(error).__name__
                result.update(id=case["id"], companies=case["companies"], years=case["years"])
                traces = [e["data"] for e in result.get("trace", []) if isinstance(e["data"], dict)]
                result["live_calls"] = [t for t in traces if t.get("node") == "live_mcp"]
                result["provider_usage"] = [t for t in traces if t.get("node") == "provider_usage"]
                result["runtime_unchanged"] = runtime_hashes() == frozen
                report["cases"].append(result)
                write_json(args.output, sanitized(report))
                terminal = result.get("terminal") or {}
                print(json.dumps({"id": case["id"], "profile": args.profile,
                                  "status": terminal.get("data", {}).get("status"), "seconds": result.get("seconds"),
                                  "sources": len(result["sources"]), "live_calls": len(result["live_calls"]),
                                  "error_type": result.get("error_type")}), flush=True)
        await asyncio.gather(*(capture(case) for case in cases))
    assert len(report["cases"]) == len(cases)
    assert all(row["runtime_unchanged"] for row in report["cases"])
    print(json.dumps({"completed": len(report["cases"]), "statuses": dict(Counter(
        (row.get("terminal") or {}).get("data", {}).get("status", "missing") for row in report["cases"]))}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--url", default="http://127.0.0.1:8096")
    parser.add_argument("--profile", choices=("codex", "api"), default="codex")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--concurrency", type=int, choices=(1, 2), default=2)
    parser.add_argument("--case", action="append")
    parser.add_argument("--resume", action="store_true")
    asyncio.run(run(parser.parse_args()))
