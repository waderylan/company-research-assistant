"""Run the frozen M15 probe set against a running server and record measured results.

Usage: uv run --locked python scripts/run_probes.py --base http://127.0.0.1:8000 --out evidence.json
"""
import argparse
import json
import sqlite3
import time
from decimal import Decimal
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
PROBES = ROOT / "docs/milestones/pre-deploy-hardening/evidence/probes.json"
LEDGER = ROOT / "artifacts/live/usage.sqlite3"


def credits():
    if not LEDGER.exists():
        return 0
    with sqlite3.connect(LEDGER) as db:
        return db.execute("SELECT COALESCE(SUM(credits),0) FROM calls").fetchone()[0]


def parse(lines):
    event = None
    for line in lines:
        if line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:") and event:
            try:
                yield event, json.loads(line[5:])
            except json.JSONDecodeError:
                pass


def run(client, base, body, timeout):
    record = {"request": {k: v for k, v in body.items() if k != "question"} | {"question_chars": len(body["question"])}}
    started = time.monotonic()
    tokens, answer, calls, tavily, routes, errors, nodes = [], None, [], [], [], [], []
    first = None
    try:
        with client.stream("POST", base + "/api/chat", json=body, timeout=timeout) as response:
            record["status"] = response.status_code
            if response.status_code != 200:
                response.read()
                record["detail"] = response.text[:500]
            else:
                for kind, data in parse(response.iter_lines()):
                    if kind == "token":
                        first = first or time.monotonic()
                        tokens.append(data)
                    elif kind == "answer":
                        answer = data if isinstance(data, str) else json.dumps(data)[:6000]
                    elif kind == "error":
                        errors.append(data)
                    elif kind == "trace":
                        node = data.get("node")
                        nodes.append(node)
                        if node == "provider_usage":
                            calls.append({k: data.get(k) for k in ("agent", "provider", "model", "cost_usd", "usage", "request_seconds")})
                        elif node == "provider_route":
                            routes.append({k: data.get(k) for k in ("agent", "provider", "model", "rule", "reason")})
                        elif node == "provider_fallback":
                            routes.append({"fallback": {k: data.get(k) for k in ("agent", "blocked_provider", "provider", "model", "reason")}})
                        elif node == "live_mcp":
                            tavily.append({k: data.get(k) for k in ("agent", "tool", "outcome", "cache")})
    except httpx.HTTPError as error:
        record["status"] = None
        record["transport_error"] = type(error).__name__
    record["total_seconds"] = round(time.monotonic() - started, 2)
    record["ttft_seconds"] = round(first - started, 2) if first else None
    record["answer"] = (answer if answer is not None else "".join(tokens))[:6000]
    record["errors"] = errors
    record["calls"] = calls
    record["routes"] = routes
    record["tavily"] = tavily
    record["trace_nodes"] = sorted({n for n in nodes if n})
    record["cost_usd"] = str(sum((Decimal(c["cost_usd"]) for c in calls if c.get("cost_usd")), Decimal(0)))
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--out", required=True)
    parser.add_argument("--ids", nargs="*")
    parser.add_argument("--modes", nargs="*", default=["scoped", "bare"])
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("--profile", default="api")
    options = parser.parse_args()
    spec = json.loads(PROBES.read_text(encoding="utf-8"))
    results = []
    with httpx.Client() as client:
        for probe in spec["probes"]:
            if options.ids and probe["id"] not in options.ids:
                continue
            for mode in options.modes:
                if probe.get("bare_only") and mode != "bare":
                    continue
                body = {"question": probe["question"], "generation_profile": options.profile}
                if mode == "scoped":
                    body |= probe["scoped"] or spec["default_scope"]
                before = credits()
                result = {"id": probe["id"], "mode": mode, "question": probe["question"][:120],
                          "pass_condition": probe["pass_condition"], **run(client, options.base, body, options.timeout)}
                result["tavily_credits"] = credits() - before
                results.append(result)
                print(probe["id"], mode, result["status"], result["total_seconds"], result["cost_usd"], result["tavily_credits"], flush=True)
                Path(options.out).write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
