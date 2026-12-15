# M13 — Experience and evaluation

Owner: Rylan Wade. The [milestone index](../README.md) owns order and status. Static Filings Research RAGAS uses four fixed questions; API measurements exercise the deployed branch. Whole-application checks are separate engineering evidence, not additional RAGAS metrics.

## Implemented contract

- Fixed source-reviewed development, held-out and nonmetric control fixtures live under [tests/fixtures](../../../tests/fixtures/README.md). Questions cover reported disclosures, periods, amendment scope, conditional events and cross-company interpretation. References and exact immutable spans remain outside answer generation.
- [evaluate_ragas.py](../../../scripts/evaluate_ragas.py) captures the real Research worker and runs the four pinned RAGAS collection metrics using local Codex judging and ONNX embeddings. Missing or invalid metrics remain unavailable rather than becoming zero. Explicit reference errata preserve original datasets/captures.
- [report_ragas.py](../../../scripts/report_ragas.py) exports full-precision per-question scores, timings, usage, source identities and structured judge responses. [verify_ragas_report.py](../../../scripts/verify_ragas_report.py) replays arithmetic without model calls. Recorded metric inputs retain every model-visible context, including uncited retrievals and inspected metadata.
- Explicit annual/interim/quarter scope filters improve retrieval before semantic ranking. Mixed-form requests and original/amended versions remain available; empty scope filters cannot fall back to the whole index. Company/year context remains visible to direct hosted routing.
- [Evaluation](../../evaluation.md) reports RAGAS metrics, latency, query costs, provider comparisons, and reproduction. [Dated evidence](evidence/RAGAS_2026-10-22.json) preserves experimental details, cohort identities, and source/code hashes.

## Verification and reproduction

Use the [root README](../../../COURSEWORK.md#static-filing-ragas) for setup and commands. [Evaluation](../../evaluation.md) identifies generation/judge models and the measured deployment. Runtime tests, RAGAS scoring and browser checks retain distinct scopes.

The fixed question set is now published. Further tuning on its held-out cases requires fresh held-out questions. Hosted semantic defects remain visible even where model-judged faithfulness reaches its ceiling.

## Integrated evidence and limits

- [Evaluation](../../evaluation.md#behavior-checks-and-limits) records checked arithmetic, quotations, shared MCP and browser behavior with their measured runtime identity.
- [M14](../deployment/README.md) defines the branch URL, runtime resources, credentials and per-instance storage limits.
- The RAGAS scores in evaluation cover the static Research worker only. No unified score for all five specialists, live-web factual accuracy, or semantic risk-label accuracy is claimed. Small cohorts and stochastic judging retain the limitations in evaluation.
- [Submission](../../submission.md) tracks required documents, final packaging, and upload.
