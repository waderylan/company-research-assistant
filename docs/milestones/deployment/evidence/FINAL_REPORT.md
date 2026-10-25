# M14 deployment report — 2026-10-24 Pacific

Owner: Rylan Wade. UTC run date 2026-10-25. Product release `caa841bac918d380796e7c5fbc2d6542eaa4f3fb`; branch `m14-deploy`; final Cloud Run revision `csci599-a2-00003-5c9`. The [milestone index](../../README.md) owns status. The URL is stored only in ignored `.cloud-run-url` in `hw2-deploy`; it is redacted from committed evidence.

## Deployment and verification

- Branched from the clean Claude Code final handoff `caa841b`; no rejected `m15-grader-readiness` product code was used. Generated runtime data came from `hw2-pre-deploy`; only the explicitly authorized four credentials came from `HW2/.env`.
- Clean-checkout Docker build and mount-free local filing/greeting checks pass: [local evidence](LOCAL_ACCEPTANCE.json). Image runs as `appuser`; 307 `/app` files contain no provider-key values or `.env` files, and image configuration contains no provider keys.
- Existing project `csci-599-hw2`, `us-west1`, service `csci599-a2`; billing linked. Created registry `hw2`, dedicated runtime account and four Secret Manager secrets with per-secret accessor grants. Original secret versions are preserved; no rotation or deletion was performed. HW1 was not accessed or changed.
- Final settings: 2 GiB, one CPU, concurrency four, timeout 900 s, automatic scaling minimum zero/maximum one; API generation, risk live checks off, Gemini review and 15,000-token cap. NVIDIA pacing stays. Local CLI authentication is absent from Cloud Run.
- FastAPI serves the public HTML root and `/static` assets. Installed Google Chrome verifies timeline, citations, model/provider cards, routing summary and Stop; [browser record](BROWSER.json), [screenshot](CHROME_PUBLIC.png). Actual SSE contains 63 token events, tool/evidence events, route before usage and token before final answer before completion.
- [Frozen probes](PUBLIC_PROBES.json): 55 requests, 53 HTTP 200 and two expected HTTP 422; one G13 bare SSE error. [Acceptance review](PROBE_REVIEW.md): 18 Pass, 9 Partial, 1 Fail among bare captures; these are coverage judgments, not an independent financial accuracy score.
- Four unfamiliar questions submitted simultaneously all complete with verified citations, four distinct request IDs and issuer-isolated sources, in 92.25 s. The application admits two worker turns concurrently under its semaphore; Cloud Run accepts four HTTP requests.
- The extra live request shows both Filings Research and Current Developments calling shared Tavily MCP; all 10 live/filing inspection links return 200. Final Quant produces checked calculations and downloadable artifacts; all 14 separate HTTP link requests return 200. Links remain ephemeral across instance replacement.
- All 12 deployed static RAGAS captures and 48 scores are recorded; [scores and comparison](RAGAS_DEPLOYED.md). Web search is disabled for these captures. The final production image restores `main:app`; measurement routes return 404 and Codex generation returns 400.

## Measured latency, memory and cost

| Check | Result and basis |
| --- | --- |
| Natural idle cold request | TTFT **47.68 s**, total **51.19 s**, HTTP 200, cited complete answer |
| Matched warm requests (n=3) | Median TTFT **19.02 s**, total **22.61 s**; total range 16.89–33.24 s |
| Warm provider cost | Mean **$0.00808521** per matched request, token estimate |
| Full frozen probe timings | Total median 21.27 s, maximum 201.92 s; answer TTFT median 38.42 s over 29 token-emitting requests |
| Cloud container memory | Highest observed monitoring sample **1087.1 MiB** under 2 GiB; sampling is not an instantaneous peak |
| Process/index behavior | Measurement-revision RSS high water **502.3 MiB**; SQLite 213,553,152 bytes plus WAL/SHM, writable in place; no `/tmp/chroma_index` copy. Local Docker writable layer 233 MB. Cloud overlay copy-up bytes are not separately exposed. |
| Frozen provider cost per request | Median $0.00380266, mean $0.01402328, max $0.10745938 across all 55 attempts including two 422s |
| Cloud baseline gross compute estimate | $0.082104 from 2831.180 observed billable seconds, before free tier/credits; exclusions in [usage](USAGE.md) |

The natural-idle shutdown at `2026-10-25T04:16:06.491042Z` precedes the first request at `2026-10-25T04:17:52.407889+00:00`; a new instance starts at `2026-10-25T04:18:02.668465Z`. The same AMD amendment question is used for cold and warm requests. Adaptive tool rounds vary, so timing differences do not isolate platform startup alone. A first manual-disable/re-enable diagnostic returned 500; the next forced-activation sample started after the container had already restarted and is excluded from the cold headline. Those diagnostic costs remain in the ledger. [Machine-readable measurements](MEASUREMENTS.json) preserve the basis.

| Deployed RAGAS cohort | n | Faithfulness | Answer relevance | Context precision | Context recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| deployed_development | 8 | 0.9693 | 0.7778 | 0.6881 | 0.9583 |
| deployed_heldout | 4 | 0.9500 | 0.8043 | 0.8553 | 0.7000 |

Known generation spend for this milestone: **Nebius $0.74375364, Gemini $0.22131900, NVIDIA $0, Tavily 90 estimated credits**. One canceled request has unobserved usage; it is not assumed free. The local subscription judge adds no provider-key cost. These are token/credit estimates, not account invoices; [USAGE](USAGE.md) preserves pre-batch estimates, measured phases and exclusions.

## Working commands

The [root README](../../../../README.md#container-image-and-cloud-run) owns the deployment recipe; `deploy/deploy_service.py` contains the exact gcloud flags and captures the URL without printing it. Commands run include:

```powershell
git fetch origin
git worktree add ../hw2-deploy -b m14-deploy origin/pre-deploy-hardening
uv sync --locked
docker build -t hw2-m14:caa841b .
gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com cloudbuild.googleapis.com monitoring.googleapis.com billingbudgets.googleapis.com --project csci-599-hw2 --quiet
gcloud artifacts repositories create hw2 --repository-format=docker --location us-west1 --description='CSCI 599 Assignment 2 images' --project csci-599-hw2 --quiet
gcloud iam service-accounts create csci599-a2-runtime --display-name='CSCI 599 A2 runtime' --project csci-599-hw2 --quiet
uv run --locked python deploy/cloud_setup.py budget
uv run --locked python deploy/cloud_setup.py secrets
gcloud auth configure-docker us-west1-docker.pkg.dev --project csci-599-hw2 --quiet
docker tag hw2-m14:caa841b us-west1-docker.pkg.dev/csci-599-hw2/hw2/csci599-a2:caa841b
docker push us-west1-docker.pkg.dev/csci-599-hw2/hw2/csci599-a2:caa841b
uv run --locked python deploy/deploy_service.py
```

## Failures, corrections and remaining work

Budget CLI failures were resolved with stable Monitoring/Budget REST APIs, an explicit quota-project header and the v1 `notificationsRule` field. A stalled parallel measurement-image upload succeeded after restarting only its upload client. Local Docker port publication failed once; in-container ASGI validation and actual Cloud Run routes passed. Windows judge cleanup at `src/codex_transport.py:70` timed out twice; only unavailable context-precision metrics were retried, preserving valid scores. Artificial service re-enablement briefly returned 500; the actual natural-idle test succeeds.

Product findings remain at the file:line locations in [PROBE_REVIEW](PROBE_REVIEW.md): invalid tool arguments, incomplete risk/segment/R&D coverage, whole-request handling of an unsupported year, common-year scope for latest-company requests, an unavailable review, stale capability text, and stock-price content despite the scope exclusion. No product source, prompt, test fixture, earlier RAGAS file or `PROCESS_LOG.md` was changed.

Corrections to the stale brief: existing HW2 project/service instead of project creation; Artifact Registry instead of the GCR draft; no default-project change; all four secrets with a dedicated runtime identity; Gemini capped review; retained NVIDIA pacing; maximum one instance; 900-second timeout; required deployed static RAGAS; FastAPI-hosted UI; ephemeral links explicitly qualified. No resource, worktree or file was deleted.

Rollback preserves revisions:

```powershell
gcloud run services update-traffic csci599-a2 --to-revisions csci599-a2-00001-flg=100 --region us-west1 --project csci-599-hw2 --quiet
```

Monitor with `uv run --locked python deploy/observe_cloud.py`, Cloud Run logs/metrics, the verified [HW2 budget](BUDGET.json), and the [provider dashboards](../../provider-routing/README.md#provider-dashboards). Per-instance records are advisory and reset on replacement. The budget emails are configured at 50/90/100% of $10 monthly; delivery at a spending threshold was not exercised.

The [deployment checklist follow-up](../../documentation-audit/evidence/CHECKLIST.md) rechecks deployment-dependent rows. [Archive verification](ARCHIVE_CHECK.json) records its checked commit; the process log is still a template. Rylan Wade writes that personal reflection, rebuilds the final ZIP with `scripts/export_submission.py`, and submits the archive plus live URL. Ubuntu-22.04 was terminated at Rylan Wade's request; no remaining task uses it.

## UI label follow-up — 2026-10-25 UTC

After the measured M14 release above, commit `b5ffe77` updates the hosted selector to include Gemini review when configured and enabled. Revision `csci599-a2-00004-msx` uses image `us-west1-docker.pkg.dev/csci-599-hw2/hw2/csci599-a2:ui-label-b5ffe77`, built on the measured image with only `main.py` and `web/index.html` replaced. Routing and scaling settings are unchanged. The existing Cloud Run profile test passes; public runtime metadata and installed Google Chrome both show `Hosted (NVIDIA + Nebius + Gemini review)`. These checks make no generation calls.

The reported slow page load matches an HTTP 200 root request at `2026-10-25T04:46:00.914493Z` with server latency 16.6755 s and an autoscaling instance start at `04:46:00.933789Z`. A subsequent warm external root request takes 0.72 s. This measures loading the page, separately from answer TTFT above. Minimum instances remains zero, so the first visit after idle can incur container startup delay.

The subsequent [UI-first startup report](STARTUP_REPORT.md) records release `b4640e2`, separate measurements and regression checks. It preserves the original M14 results above at their measured release.
