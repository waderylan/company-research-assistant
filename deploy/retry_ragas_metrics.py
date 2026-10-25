"""Retry only unavailable judge metrics, preserving valid scores and initial evidence."""

import argparse
import asyncio
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ragas.metrics.collections import AnswerRelevancy, ContextPrecision, ContextRecall, Faithfulness
from scripts.evaluate_ragas import dataset, formatted_context
from scripts.ragas_support import CodexJudge, JUDGMENT_CONTEXT, LocalJudgeEmbedding
from src.source_collection import digest, now, write_json


async def main(args):
    report = json.loads(args.scores.read_text(encoding="utf-8"))
    capture = json.loads(args.capture.read_text(encoding="utf-8"))
    assert report["capture_sha256"] == digest(args.capture.read_bytes())
    references = {c["id"]: c for c in dataset(args.dataset)}
    for correction in (report.get("reference_errata") or {}).get("corrections", []):
        case = references[correction["id"]]
        assert digest(case["reference"].encode()) == correction["original_reference_sha256"]
        case["reference"] = correction["corrected_reference"]
    rows = {c["id"]: c for c in capture["cases"]}
    judge, embeddings = CodexJudge(args.cache, concurrency=1), LocalJudgeEmbedding()
    for scored in report["cases"]:
        for name, previous in list(scored["metrics"].items()):
            if previous["status"] == "scored":
                continue
            assert previous["value"] is None, "Never replace an available numeric score"
            row, case = rows[scored["id"]], references[scored["id"]]
            definitions = {"faithfulness": (Faithfulness(llm=judge), ("user_input", "response", "retrieved_contexts")),
                           "answer_relevancy": (AnswerRelevancy(llm=judge, embeddings=embeddings, strictness=3), ("user_input", "response")),
                           "context_precision": (ContextPrecision(llm=judge), ("user_input", "retrieved_contexts", "reference")),
                           "context_recall": (ContextRecall(llm=judge), ("user_input", "retrieved_contexts", "reference"))}
            inputs = {"user_input": case["question"], "response": row["result"]["answer"],
                      "retrieved_contexts": [formatted_context(c) for c in row["contexts"]], "reference": case["reference"]}
            context = scored["id"] + ":" + name
            token = JUDGMENT_CONTEXT.set(context)
            began = time.monotonic()
            try:
                metric, fields = definitions[name]
                result = await metric.ascore(**{k: inputs[k] for k in fields})
            finally:
                JUDGMENT_CONTEXT.reset(token)
            report.setdefault("transport_retry_history", []).append({"id": scored["id"], "metric": name,
                "previous": previous, "initial_scores_sha256": digest(args.scores.read_bytes()), "retried_at": now()})
            assert math.isfinite(float(result.value)), "An unavailable metric cannot be published as a number"
            scored["metrics"][name] = {"value": float(result.value), "status": "scored", "reason": result.reason,
                                       "seconds": round(time.monotonic()-began, 3)}
            report["judge_calls"] = [call for call in report["judge_calls"] if call.get("context") != context] + [call for call in judge.calls if call.get("context") == context]
            scored["status"] = "scored" if all(m["status"] == "scored" for m in scored["metrics"].values()) else "incomplete"
            print(scored["id"], name, "transport retry scored", result.value, flush=True)
    write_json(args.output, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("dataset", "capture", "scores", "output", "cache"):
        parser.add_argument("--" + name, type=Path, required=True)
    asyncio.run(main(parser.parse_args()))
