# M14 — Deployment and submission

Owner: Rylan Wade. The [milestone index](../README.md) owns status and order. [Final report](evidence/FINAL_REPORT.md) records the commands, measurements, failures, rollback and monitoring; [evaluation](../../evaluation.md#cloud-run-deployment-2026-10-24) owns the measured results.

## Verified deployed behavior

- The public service is `csci599-a2` in the existing `csci-599-hw2` project, region `us-west1`. Original M14 measurements use release `caa841b`; the [UI-first startup follow-up](evidence/STARTUP_REPORT.md) records release `b4640e2` and its separate verification. The live URL stays in ignored `.cloud-run-url`; committed evidence redacts it.
- FastAPI serves `web/index.html` at `/`, static assets at `/static`, and SSE chat from the same service. Real Google Chrome checks timeline, citation inspection, Stop, provider/model cards and routing summary.
- The image contains corpus, financial snapshots, Chroma and the ONNX embedding model. Runtime keys come from four Secret Manager bindings. The runtime account has per-secret access; no local Codex authentication enters Cloud Run.
- API profile, risk live checks off, Gemini review capped at 15,000 input tokens; NVIDIA pacing retained. Service settings are 2 GiB, one CPU, concurrency four, 900-second timeout, minimum zero and maximum one instance.
- All 55 frozen requests run; public findings retain one failed official-update request and partial answers. Four fresh simultaneous requests complete with isolated cited sources. Both Research and Current Developments call shared Tavily MCP in one extra request. See [probe review](evidence/PROBE_REVIEW.md).
- Natural-idle cold and matched warm requests are measured on the final production revision. Source/live/Quant inspection links work across separate requests on one instance. Temporary files and ledgers are lost on replacement; no durable conversation state is claimed.
- [Deployed static RAGAS](evidence/RAGAS_DEPLOYED.md) uses the same development and original held-out cohorts, four metrics and local Codex judge; generation goes through Cloud Run with web search disabled. Earlier RAGAS evidence remains unchanged. The final production entry point exposes no measurement routes.

## Evidence and limits

[Measurements](evidence/MEASUREMENTS.json), [usage ledger](evidence/USAGE.md), [browser record](evidence/BROWSER.json), [screenshot](evidence/CHROME_PUBLIC.png), [budget](evidence/BUDGET.json), and [archive check](evidence/ARCHIVE_CHECK.json) distinguish measured behavior from estimates. Provider costs use token counts; Cloud Run cost is a gross telemetry-based estimate before credits/free allowances, not an invoice. Per-instance records are advisory. Product defects are recorded with source locations and were not fixed during deployment.

The [README](../../../README.md#container-image-and-cloud-run) owns the runnable deployment recipe. The report lists corrected stale assumptions: target project/service, Artifact Registry, four secrets, dedicated identity, routing/review settings, single-instance limit, timeout, NVIDIA pacing and deployed RAGAS.

Rylan Wade writes his personal `PROCESS_LOG.md`, rebuilds the final archive with `scripts/export_submission.py`, and submits the archive and public URL. The process log stays a template until he supplies it.
