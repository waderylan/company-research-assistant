"""Capture the unchanged static Research worker through the public Cloud Run URL."""

import argparse
import json
import sys
import time
import traceback
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.evaluate_ragas import dataset, metadata, verify_references
from scripts.ragas_support import observed_contexts, runtime_hashes
from src.research_index import ResearchIndex
from src.source_collection import digest, now, write_json

sys.excepthook = lambda kind, error, tb: print("".join(traceback.format_exception(kind, error, tb)).replace(
    Path(".cloud-run-url").read_text().strip(), "[URL REDACTED]"), file=sys.stderr)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dataset", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
base = Path(".cloud-run-url").read_text().strip()
cases = dataset(args.dataset)
index = ResearchIndex(Path("data/corpus").resolve(), Path("chroma_index").resolve())
spans = verify_references(cases, index)
with httpx.Client(timeout=600) as client:
    before = client.get(base + "/_m14/runtime").raise_for_status().json()
    assert before["runtime_hashes"] == runtime_hashes(), "Deployed source differs from scoring source"
    assert before["corpus_fingerprint"] == index.fingerprint, "Deployed corpus differs from reviewed references"
    report = {**metadata(), "kind": "Public Cloud Run direct static Filings Research worker; web disabled",
              "base_url": "[URL REDACTED; ignored .cloud-run-url]", "profile": "api",
              "dataset_sha256": digest(args.dataset.read_bytes()), "corpus_fingerprint": index.fingerprint,
              "reference_spans_checked": spans, "revision": before["revision"],
              "provider_ledger_before": before["providers"], "cases": []}
    for case in cases:
        began = time.monotonic()
        # Never send the reference answer, expected facts, reference contexts or judge data.
        body = {k: case[k] for k in ("question", "companies", "years")}
        try:
            result = client.post(base + "/_m14/research", json=body)
            if result.status_code != 200:
                raise RuntimeError(f"Remote worker HTTP {result.status_code}")
            row = result.json()
            row.update(id=case["id"], checked_at=now(), contexts=observed_contexts(row["events"]))
            row["timing"]["public_http_seconds"] = round(time.monotonic() - began, 3)
            assert not any(e["type"] == "trace" and e["data"].get("node") == "live_mcp" for e in row["events"])
        except (httpx.HTTPError, RuntimeError, ValueError) as error:
            row = {"id": case["id"], "capture_error": (type(error).__name__ + ": " + str(error)).replace(base, "[URL REDACTED]")}
        report["cases"].append(row)
        write_json(args.output, report)
        print(case["id"], "captured" if "capture_error" not in row else "unavailable",
              len(row.get("contexts", [])), "contexts", row.get("timing", {}).get("total_seconds"), "seconds", flush=True)
    after = client.get(base + "/_m14/runtime").raise_for_status().json()
    report["runtime_unchanged"] = before["runtime_hashes"] == after["runtime_hashes"] == runtime_hashes()
    report["provider_ledger_after"] = after["providers"]
    report["tavily_credit_delta"] = after["tavily"]["estimated_credits"] - before["tavily"]["estimated_credits"]
    assert report["tavily_credit_delta"] == 0
    write_json(args.output, report)
