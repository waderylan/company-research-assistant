# M14 — Deployment and submission

Owner: Rylan Wade. The [milestone index](../README.md) owns status and order. The [README](../../../README.md#container-image-and-cloud-run) owns portable deployment commands; [evaluation](../../evaluation.md#latency) owns measured results. Recorded evidence below retains its original source and runtime identity.

The [worker-latency experiment](evidence/WORKER_LATENCY_2026-10-27.md) compares main with `perf/worker-latency` on test-only revisions. It records answer TTFT and full request time separately; public traffic remains on revision `csci599-a2-00016-geq`.

## Grading-readiness deployment (2026-10-27 UTC)

[Release acceptance](evidence/GRADING_READINESS_RELEASE_2026-10-27.md) records runtime source `91d9618`, revision `csci599-a2-00016-geq` at 100% traffic, staged and public requests, real browser streaming, shared MCP and concurrent isolation. A10's missing after-quotation remains unfinished; Q4 calculations pass with a partial summary status. Resource settings and secret references are preserved. Reflection finalization, the final export after its commit and Brightspace submission remain required.

## Agent and retrieval reliability follow-up (2026-10-25)

The later [grading-readiness preparation](evidence/GRADING_READINESS.md) records local scope/evidence repairs, UI and chart checks, a bounded static RAGAS regression and archive reproduction. The deployment above separately records public acceptance; prior measurements retain their original runtime identities.

The [reliability report](evidence/RELIABILITY_2026-10-25.md) records the AMD risk/tool failure, malformed Apple citations, three truncated NVIDIA MD&A sections, the corrected runtime/index identity, and bounded live-provider checks. Company research brief is the first UI example: a shorter NVIDIA request that still invokes all five specialists. The original AMD Full company review remains available. New measurements are separate from the earlier formal evaluation and startup baselines.

## Original Full company review preset follow-up

Source `1fb53df` is deployed as revision `csci599-a2-00007-9hp`, verified ready with 100% traffic. The Full company review example loads the existing AMD five-specialist question and selects AMD with FY2024–FY2025. It fills the form; the user selects Research to submit. Other presets preserve their existing scope behavior.

[Focused Chrome checks](evidence/UI_PRESET_2026-10-25.json) verify coverage readiness, exact fixture wording, submitted scope against a local mock, phone layout, and the public preset without page errors. No new model or Tavily call is made. The earlier full-workflow trace establishes that this question exercises all five specialists; its frozen-web partial outcome remains explicit. No new answer-quality, RAGAS, cold-start, or cost measurement is inferred from this UI update. Earlier integration results below retain their original source identity.

## Verified main integration release (2026-10-25)

| Item | Verified identity or behavior |
| --- | --- |
| Deployed source | `86633da`, integrated and pushed to `main` |
| Application code | Unchanged from UI-first implementation `b4640e2`; later commits contain verification and documentation |
| Cloud Run revision | `csci599-a2-00006-gzj`, ready with 100% traffic at verification |
| Image | Built with the standard Dockerfile from the clean remote-main checkout; runtime files and platform digest checked |
| Runtime settings | API generation, optional capped Gemini review, risk live checks off; 2 GiB, one CPU, concurrency four, 900-second timeout, minimum zero, maximum one instance |
| Latest bounded acceptance | Eight HTTP 200 requests: seven complete and one partial Qualcomm business summary; 87 source/artifact links return HTTP 200 |
| Browser | Installed Chrome checks SSE order, routing/model cards, timeline, citation inspection, and Stop without page errors |
| Regression basis | 408 passing tests; exact retrieval equivalence across 12 fixed questions and 11,764 chunks |

[Main release record](evidence/MAIN_RELEASE_2026-10-25.json) summarizes the completed checks. It preserves the partial answer and cost exclusions. The live address stays in ignored `.cloud-run-url`; final submission includes the address separately. Subsequent documentation edits do not change the running application.

Page display and engine preparation are separate measurements. The latest first post-deployment page reaches DOM content loaded in 0.4158 seconds and readiness in 11.3105 seconds; a warm reload reaches readiness in 0.5045 seconds. These are not natural-idle cold samples. The [UI-first report](evidence/STARTUP_REPORT.md) retains the earlier natural-idle measurement and restart proof. No new formal RAGAS score is inferred from retrieval equivalence.

## Historical evaluation and persistent runtime contracts

- Original M14 measurements use release `caa841b`; the [UI-first follow-up](evidence/STARTUP_REPORT.md) measures `b4640e2`. Their account-specific commands and identifiers are historical evidence, not the TA deployment recipe.
- FastAPI serves `web/index.html` at `/`, static assets at `/static`, and SSE chat from the same service. Real Google Chrome checks timeline, citation inspection, Stop, provider/model cards and routing summary.
- The image contains corpus, financial snapshots, Chroma and the ONNX embedding model. Runtime keys come from four Secret Manager bindings. The runtime account has per-secret access; no local Codex authentication enters Cloud Run.
- API profile, risk live checks off, Gemini review capped at 15,000 input tokens; NVIDIA pacing retained. Service settings are 2 GiB, one CPU, concurrency four, 900-second timeout, minimum zero and maximum one instance.
- All 55 frozen requests run; public findings retain one failed official-update request and partial answers. Four fresh simultaneous requests complete with isolated cited sources. Both Research and Current Developments call shared Tavily MCP in one extra request. See [probe review](evidence/PROBE_REVIEW.md).
- Natural-idle cold and matched warm requests retain the revision identity in each record. Source/live/Quant inspection links work across separate requests on one instance. Temporary files and ledgers are lost on replacement; no durable conversation state is claimed.
- [Deployed static RAGAS](evidence/RAGAS_DEPLOYED.md) uses the same development and original held-out cohorts, four metrics and local Codex judge; generation goes through Cloud Run with web search disabled. Earlier RAGAS evidence remains unchanged. The final production entry point exposes no measurement routes.

## Evidence and limits

[Measurements](evidence/MEASUREMENTS.json), [usage ledger](evidence/USAGE.md), [browser record](evidence/BROWSER.json), [screenshot](evidence/CHROME_PUBLIC.png), [budget](evidence/BUDGET.json), and [archive check](evidence/ARCHIVE_CHECK.json) distinguish measured behavior from estimates. Provider costs use token counts; Cloud Run cost is a gross telemetry-based estimate before credits/free allowances, not an invoice. Per-instance records are advisory. Product defects are recorded with source locations and were not fixed during deployment.

The original [deployment report](evidence/FINAL_REPORT.md) records measured failures and account-specific provisioning. The portable README recipe uses the deployer's own project and Secret Manager values without embedding account credentials. It is checked against source and CLI syntax; a separate fresh-project provisioning run is not claimed.

[Submission](../../submission.md) tracks the remaining personal process log, final export after committed edits, and upload. Dated archive checks describe their original source commits; regenerate the source ZIP after the reflection is committed.
