# M14 — Deployment and submission

Owner: Rylan Wade. This milestone turns the verified local application into a public Cloud Run service, repeats acceptance against the deployed runtime, and assembles the assignment deliverables. The [milestone index](../README.md) owns status and order.

## Release inputs

- [M15](../pre-deploy-hardening/README.md) and [M16](../deploy-safety/README.md) are verified locally and precede this milestone. They supply:
  - the container image, built from the committed `Dockerfile` with the Chroma index, corpus, financials and ONNX embedding model baked in;
  - scope handling for bare questions and hosted routing policy `m11-v3` across three providers (Nebius, NVIDIA, Gemini);
  - runtime paths under `/tmp` and ledgers that degrade to memory instead of stopping the app;
  - `GENERATION_PROFILE=api` by default on Cloud Run.
- The [assignment](../../reference/assignment/Assignment_2_Description.md) governs the final archive, URL, metrics, and grading requirements. The local Codex CLI/bridge is a development tool and cannot serve Cloud Run.
- The app treats turns as self-contained and claims no durable multi-turn state, so no external state store is added. Ledgers, Tavily snapshots and Quant artifacts live under `/tmp` per instance and are lost on restart.

## Work to implement

- Build the image with Cloud Build from the [README draft commands](../../../README.md#container-image-and-cloud-run-draft-m14-verifies) and verify cold startup within platform limits. The README commands are an unrun draft; this milestone runs them against a fresh GCP project and corrects them.
- Configure the service as the draft does: 2 GiB memory (the 213 MB `chroma.sqlite3` is copied up on write and counts toward memory; M15 measured about 440–615 MB resident and a 214 MB writable layer), 1 CPU, concurrency 4, timeout 300 s, min instances 0, max instances 3 (use 1 if artifact links must resolve; see below).
- Inject `NEBIUS_API_KEY`, `NVIDIA_API_KEY`, `TAVILY_API_KEY` and, optionally, `GEMINI_API_KEY` from Secret Manager, and grant the runtime service account `secretAccessor`. Without the Gemini key, small reviews fall back to Nebius with a visible reason. No code blocks spend; account limits are instructions in [AGENTS.md](../../../AGENTS.md). NVIDIA pacing and the usage ledger are per instance, advisory and not durable; the provider and Tavily dashboards are the record of spend.
- Make source inspection, original downloads, financial snapshots, and hashed Quant artifacts work across real HTTP requests. Because they live in per-instance `/tmp`, a link works only on the instance that created it. Test with max instances 1, or show the links resolve under the chosen settings; record the result and the setting in [architecture](../../architecture.md#durable-state). A link that fails across instances is a limit to document, not to hide.
- Preserve SSE token streaming, scope validation, route/provider reasons (including the review provider and any fallback reason), worker/tool trace, partial outcomes, citation identity, and credential redaction. A provider or MCP outage must produce an inspectable result instead of an unexplained crash.
- Run the fixed evaluation and fresh unfamiliar questions against the public URL. Record retrieval, model and total latency, time to first token, first idle (cold) request versus warm requests, concurrency, failures, token- or billing-based cost per query, and the provider comparison, using cloud observations rather than local timings. The local numbers in [evaluation](../../evaluation.md) are labelled local and are not replaced by this milestone's.

## Acceptance and submission

1. The public Cloud Run URL loads after an idle cold start and answers arbitrary reasonable questions. Exercise a filing RAG question, a GAAP data question, Quant, a risk summary, current developments, a live official-update check, a bare question with no company or year, a greeting or off-domain question, an unsupported-company web-only question, and an empty question (HTTP 422), in browser and API; inspect sources and downloads.
2. Trace normal calls to NVIDIA, Nebius and, when its key is set, Gemini. Confirm each turn shows the provider, the routing reason and, for reviews, the review provider. Trace the same Tavily MCP tool called by Filings Research and by Current Developments. Verify correct dates, bounded Tavily use (the project allows 2,000 credits, about 98 of the M15 job's 100 used), and no exposed keys in responses or logs.
3. Run concurrent requests and cancellation; inspect memory use against the 2 GiB setting, timeout behavior, result isolation, artifact access across requests, and application logs (startup profile and Tavily mode lines, request log). Check Gemini spend on its dashboard after the run and keep live Gemini calls to the budget set for the session.
4. Run `scripts/export_submission.py` and check the archive: no `.env*` except `.env.example`, no `AI_TRANSCRIPT.md`, no `artifacts/`, no index or raw corpus, with `requirements.txt`, `PROCESS_LOG.md`, `README.md`, `docs/` and source present. Publish the measured numbers in [evaluation](../../evaluation.md), replacing "pending M14", and record the public URL and the [submission checklist](../documentation-audit/evidence/CHECKLIST.md) rows that this milestone changes.
5. Rylan Wade writes his own 200–300-word [process log](../../../PROCESS_LOG.md) across its four required sections. Do not fabricate or ghostwrite that personal reflection. Check the final archive contains the completed log before claiming submission readiness.

Resolve the GCP project and region, secret path, artifact retention, model access and cost ceiling from actual resources during implementation. A local-only image or a URL that answers only rehearsed questions does not meet the assignment.
