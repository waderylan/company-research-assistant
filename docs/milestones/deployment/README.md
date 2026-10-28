# M14 — Deployment and submission

Owner: Rylan Wade. The [milestone index](../README.md) owns status; [evaluation](../../evaluation.md) owns measured results. The [README](../../../README.md#container-image-and-cloud-run) owns the portable TA deployment recipe.

## Deployment

| Item | Production |
| --- | --- |
| URL | [Cloud Run application](https://csci599-a2-s44x3gjlia-uw.a.run.app) |
| Revision | `csci599-a2-main-41ee8c1` |
| Application source | `41ee8c1` on `main` |
| Image digest | `sha256:9763b771bce7be19f94707a052ef736f06dd50455e491559f0767e504ea0b438` |
| Generation | API profile; NVIDIA, Nebius and optional capped Gemini review |
| Resources | One CPU, 2 GiB, concurrency four, 900-second timeout, minimum zero, maximum one instance |
| Live checks | Tavily enabled; automatic Risk Summary searches off |
| Credentials | Runtime Secret Manager bindings; no local CLI authentication |

The default service URL routes 100% of traffic to this revision. The `latency-candidate` tag points to the same revision. The `latency-baseline` and `grading-readiness` tags retain separate comparison revisions; use the default URL for the submission.

All 59 packaged runtime files match application commit `41ee8c1` byte for byte. Downloaded image layers and the OCI revision label verify independently of local Docker. The [measurement record](evidence/BRANCH_EVALUATION_2026-10-28.json) identifies the evaluated image separately; the production deployment smoke check is not a new latency or RAGAS evaluation.

## Runtime contracts

FastAPI serves the vanilla HTML/JS interface and SSE chat from `main:app`; no measurement-only endpoint is enabled. The image includes the prepared corpus, SEC financial snapshots, Chroma index and checksum-verified ONNX embedding model. Source/code changes require an image rebuild and deployment; changing a Markdown page does not update the service.

Requests are single-turn. Ledgers, Tavily snapshots, retrieval caches and Quant downloads are per instance and disappear on replacement. Inspection links work across requests on the instance that creates them; no durable conversation or artifact persistence is claimed.

## Verification

[Evaluation](../../evaluation.md) contains one current result set for each required aspect: fixed-question RAGAS, cold/warm latency, per-query costs and actual provider use. The deployed checks cover filing retrieval, source-supported quotations, checked financial calculations, shared Tavily MCP, visible browser streaming, routing, timeline, citation inspection and Stop. All 27 checked source/artifact links respond successfully; Quant charts separate USD and percentage units.

The full regression suite passes 485 tests and four subtests. A Chrome smoke check against the production image confirms question-only Qualcomm FY2025 scope, cited annual revenue of USD 44,284,000,000, and actual Nebius, NVIDIA and Gemini use. The default URL serves the exact committed interface without company/year controls. Answer-quality limits remain explicit in evaluation. Correct citations, HTTP success and a completion status do not prove every claim.

## Submission actions

The [submission checklist](../../submission.md) owns the required deliverables. The personal reflection is committed and the production URL is selected. Final archive export, revision/payload verification, and Brightspace upload remain required. A separate TA-owned project deployment is not verified.
