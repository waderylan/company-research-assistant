# M14 — Deployment and submission

Owner: Rylan Wade. The [milestone index](../README.md) owns status; [evaluation](../../evaluation.md) owns measured results. The [README](../../../README.md#container-image-and-cloud-run) owns the portable TA deployment recipe.

## Deployment

| Item | Current branch |
| --- | --- |
| URL | [Branch Cloud Run application](https://latency-candidate---csci599-a2-s44x3gjlia-uw.a.run.app) |
| Revision | `csci599-a2-00022-wis` |
| Application source | `e243767` |
| Image digest | `sha256:a99582a6ca3c08359fa94cba15c27d0804358efd8793483402433e927b64941d` |
| Generation | API profile; NVIDIA, Nebius and optional capped Gemini review |
| Resources | One CPU, 2 GiB, concurrency four, 900-second timeout, minimum zero, maximum one instance |
| Live checks | Tavily enabled; automatic Risk Summary searches off |
| Credentials | Runtime Secret Manager bindings; no local CLI authentication |

One Cloud Run service exposes the branch through its `latency-candidate` tag. The default service URL routes 100% of traffic to revision `csci599-a2-00016-geq`; it does not run this branch. The baseline tag points to revision `csci599-a2-00018-xev`. Promoting the candidate to the default URL remains a deployment action.

All 48 source/prompt files in the candidate image match the committed runtime content, allowing Git newline conversion. Image-layer digests and source bytes verify independently of local Docker. [Evidence](evidence/BRANCH_EVALUATION_2026-10-28.json) binds measurements to this image and revision.

## Runtime contracts

FastAPI serves the vanilla HTML/JS interface and SSE chat from `main:app`; no measurement-only endpoint is enabled. The image includes the prepared corpus, SEC financial snapshots, Chroma index and checksum-verified ONNX embedding model. Source/code changes require an image rebuild and deployment; changing a Markdown page does not update the service.

Requests are single-turn. Ledgers, Tavily snapshots, retrieval caches and Quant downloads are per instance and disappear on replacement. Inspection links work across requests on the instance that creates them; no durable conversation or artifact persistence is claimed.

## Verification

[Evaluation](../../evaluation.md) contains one current result set for each required aspect: fixed-question RAGAS, cold/warm latency, per-query costs and actual provider use. The deployed checks cover filing retrieval, source-supported quotations, checked financial calculations, shared Tavily MCP, visible browser streaming, routing, timeline, citation inspection and Stop. All 27 checked source/artifact links respond successfully; Quant charts separate USD and percentage units.

The full regression suite passes 482 tests and four subtests. Answer-quality limits remain explicit in evaluation. Correct citations, HTTP success and a completion status do not prove every claim.

## Submission actions

The [submission checklist](../../submission.md) owns the required deliverables. The personal reflection is committed. Final archive export, revision/payload verification, selecting or promoting the submission URL, and Brightspace upload remain required. A separate TA-owned project deployment is not verified.
