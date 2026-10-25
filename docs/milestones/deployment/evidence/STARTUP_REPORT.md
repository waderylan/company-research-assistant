# UI-first startup follow-up — 2026-10-25 UTC

Owner: Rylan Wade. Branch `startup-ui-first`, from pushed `m14-deploy` at `09ae517`. Product commits: `07afd2a` (metadata) and `b4640e2` (deferred startup). Cloud Run revision `csci599-a2-00005-zxh`; image `us-west1-docker.pkg.dev/csci-599-hw2/hw2/csci599-a2:startup-b4640e2`, registry manifest digest `sha256:243115f92399bab7697693479e2397a414dbddd527c690d54485f3976ef5846f`. URL remains in ignored `.cloud-run-url` only. Later verification/documentation commits do not change product source in that image.

## Behavior and preserved contracts

- FastAPI serves `/` and `/static` before importing Chroma, the research workflow or MCP. During initial rendering, a warmup request starts the research engine and remains open until it is ready. The UI stays visible while initialization continues. This gives initialization CPU under request-based billing; [Cloud Run's container contract](https://docs.cloud.google.com/run/docs/container-contract#cpu) allocates CPU while at least one request is processing. Startup CPU boost was already enabled.
- Initialization runs in a worker thread and publishes one shared result per instance. A question submitted early waits through SSE, with a preparation message and working Stop. Disconnecting one waiter does not cancel another request's initialization. Initialization failures produce a retryable 503 on warmup, or terminal error/completion frames for chat; another request can retry after two seconds. Direct API and source requests join initialization without requiring JavaScript.
- The build generates a 7.58 MB canonical metadata payload from the 21.57 MB original manifest. Runtime validates both hashes and current indexing settings; a missing, corrupt, changed-source or changed-settings cache falls back to the original calculation. Corpus fingerprint, all 11,764 chunks, extraction tables/offsets, source integrity checks and retrieval behavior are preserved. Original manifest and audit metadata remain in the image. HTML/PDF extraction libraries import when extraction runs.
- Models, prompts, routing, reviewer, worker tools and corpus are unchanged. Service settings remain 2 GiB, one CPU, concurrency four, maximum one/minimum zero, timeout 900 seconds, API generation, risk live checks off, Gemini review with its 15,000-token cap and NVIDIA pacing. Secret versions and runtime identity are unchanged.

## Measurements and verification

The [measurement record](STARTUP_MEASUREMENTS.json) distinguishes local Docker, warm-platform/first-engine, and natural-idle cold browser samples. Earlier M14 measurements remain historical evidence for their recorded release. A single cold sample does not establish a percentile or performance guarantee.

| Measurement | Result and basis |
| --- | --- |
| Earlier slow cold root response | 16.6755 s, Cloud Logging server request latency on revision 3 |
| New cold root response | **3.8603 s**, same server-log basis on revision 5 |
| New cold browser page | **4.624 s** first contentful paint; **4.6278 s** DOM content loaded |
| New cold engine ready | **17.9443 s** after browser navigation; shared engine initialization itself 12.372 s |
| Warm browser page (n=2) | **0.3537 / 0.4105 s** DOM content loaded; engine readiness confirmed at 0.4619 / 0.5063 s |
| Question submitted during preparation | Startup feedback at 0.3665 s; ready event at 13.1229 s; answer TTFT **25.8123 s**, total **28.8270 s**, completed with verified citations |
| Matched warm question (n=3) | Median TTFT **10.4047 s**, total **13.6141 s**; mean provider estimate **$0.00887313** |
| Container memory | Highest observed Cloud Monitoring sample **1082.7 MiB** under 2 GiB; not an instantaneous peak |

Natural shutdown is logged at `2026-10-25T06:00:00.659386Z`; the first root request starts at `06:00:23.289210Z` and a different instance starts at `06:00:23.298041Z`. Initialization reports ready at `06:00:40.183866Z`, with one attempt. The early question receives a complete cited answer with no error. Full engine readiness still takes about 17 seconds from instance start, similar to the earlier sample; the main improvement is moving that work off the page-response path. Warm model timings vary with generated tool rounds and provider load; their difference from earlier M14 numbers is not attributed to startup code.

- Full suite: **408 passed**. New regressions cover concurrent initialization, continued static/metadata availability, canceled startup/chat waiters, retry after an initialization failure, terminal SSE on initialization failure, and invalid/stale metadata caches.
- Exact retrieval comparison: the eight development and four published held-out RAGAS questions return identical passage identities, text and metadata in the same order across baseline and candidate images. Corpus fingerprint is `ff72787c66808cdb032fefaa66667777a53e20364340f0016068b95094064c3b`; both contain 11,764 chunks. These are retrieval regression checks, not new RAGAS generation/judge scores. Previous RAGAS scores stay attached to their original release.
- Standard Dockerfile builds successfully. A fresh container with no network, mounts or provider keys imports the app in 0.700 s, serves the local ASGI root in 0.022 s, initializes the engine in 2.231 s and retrieves four expected AMD passages. Local Chrome displays the page in 0.191 s while preparation is visible; engine readiness arrives at 2.649 s. These use local cached storage and are not cloud cold-start estimates.
- First public visit after deployment: page DOM content loads at 0.445 s while preparation is visible; engine readiness arrives at 12.703 s. The platform container was already running from deployment, so this is not a natural cold-start sample. Two warm reloads take 0.510/0.534 s to DOM content loaded and 0.722/0.750 s to confirmed engine readiness.
- All eight bounded public regression requests complete: filing, greeting, Quant, live web and four simultaneous company-specific filing requests. All 78 source/artifact links return HTTP 200. The simultaneous batch takes 89.832 s; the slowest Intel answer takes 89.793 s, including model/tool time. This does not isolate startup or compare identical answers against the earlier batch.
- Installed Google Chrome verifies timeline, citations, provider/model cards, routing summary and Stop. Actual SSE has 114 events, route before usage and token before answer before completion, with no page errors. The temporary measurement endpoint returns 404 on production.

Evidence: [public requests and links](STARTUP_PUBLIC.json), [browser checks](STARTUP_BROWSER.json), [Chrome screenshot](STARTUP_CHROME.png), [cold browser and early question](STARTUP_COLD_BROWSER.json), [matched warm requests](STARTUP_WARM.json), [retrieval equivalence](STARTUP_RETRIEVAL.json), [clean image](STARTUP_LOCAL.json), and [links after replacement](STARTUP_RESTART_LINKS.json). An earlier filing citation still returns 200 on the replacement instance; a prior-instance Quant artifact correctly returns 404, confirming the documented temporary-link limit.

Known follow-up provider estimates: Nebius **$0.05668432**, Gemini **$0.05587200**, NVIDIA **$0**, Tavily **6 estimated credits**. One canceled browser request has unobserved usage and is not assumed free. Page/engine initialization uses no model or Tavily calls. [USAGE](USAGE.md) preserves batch estimates and totals.

## Reliability for grading

The deployment depends on its immutable image, prepared data and Secret Manager bindings. It initializes again on a fresh instance and does not depend on a prior browser tab or development process. The warmup request provides CPU instead of assuming detached background work continues during idle. Source hashes, index fingerprint checks and metadata fallback remain active. Four HTTP requests are supported; the application still admits two worker turns at once, and Cloud Run may queue requests beyond configured concurrency.

Minimum zero retains platform cold-start delay. Provider/network availability, billing and remaining provider credits still matter. Conversation state is single-turn. Usage ledgers, Tavily snapshots and Quant artifacts remain per-instance and can disappear after replacement; startup reliability does not make those links durable. No stronger persistence claim is added.

Initial browser-test fixtures rejected the new warmup request; their local mock route was updated and the full suite passes. A first local browser attempt reached an unrelated listener on occupied port 8087; validation moved to free port 8127 without stopping that listener. No application feature was removed. The follow-up's own local containers are stopped, and Ubuntu remains stopped.

## Reproduce and roll back

Verified incremental release commands, from a clean tracked checkout:

```powershell
$image='us-west1-docker.pkg.dev/csci-599-hw2/hw2/csci599-a2:startup-b4640e2'
docker build -f deploy/Dockerfile.startup -t $image .
docker push $image
uv run --locked python deploy/deploy_service.py --image $image
uv run --locked python deploy/startup_checks.py --repeats 3 --output artifacts/m14/startup-public-initial.json
uv run --locked python deploy/startup_acceptance.py
uv run --locked python deploy/browser_check.py --headless --output-dir artifacts/m14/startup-browser
uv run --locked python deploy/startup_idle_check.py
uv run --locked python deploy/supplemental_checks.py --mode warm --output artifacts/m14/startup-warm.json
```

The standard Dockerfile also builds from prepared local data; README commands tag the current checkout commit. For retrieval equivalence, use `uv run --locked python deploy/check_retrieval_equivalence.py --output artifacts/m14/startup-retrieval-equivalence.json` with the documented baseline and candidate local containers running. No provider calls are made by the equivalence check.

Rollback traffic to the preceding label release, preserving both revisions:

```powershell
gcloud run services update-traffic csci599-a2 --to-revisions csci599-a2-00004-msx=100 --region us-west1 --project csci-599-hw2 --quiet
```

Monitor `GET /api/startup`, Cloud Run request/error/startup/memory metrics, and `uv run --locked python deploy/observe_cloud.py`. Read-only control-plane monitoring avoids waking an idle service. Provider usage and exclusions are in [USAGE](USAGE.md). Rylan Wade writes the process log, exports the final archive from this branch and submits it with the live URL.
