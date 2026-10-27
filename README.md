# Public-Company Research Assistant

Company research often starts with three separate questions: what the filing says, whether the numbers support it, and what happened afterward. This assistant combines those tasks in one cited answer. It compares original disclosures, retrieves reported financial observations, runs checked calculations, and adds dated web research when requested.

The initial audience is finance students, junior analysts, and self-directed investors researching NVIDIA, AMD, Intel, and Qualcomm. Filing coverage includes FY2024–FY2025 for all four and FY2026 for NVIDIA. Other public companies receive explicitly labeled web-only updates. The [coverage record](docs/project.md) lists the actual fiscal dates and source boundaries.

Answers expose the evidence behind the conclusion. Filing citations open the source passage; financial citations open the reported observation; calculation links open frozen inputs, code, results, and downloads. An answer reviewer checks requested outputs and removes claims unsupported by the cited evidence. Missing evidence stays visible as a partial answer.

Rylan Wade's CSCI 599 Assignment 2. The [documentation map](docs/README.md) links the architecture, evaluation, and submission requirements.

## Research workflows

These sample calls come from the [public checks recorded on October 25, 2026](docs/milestones/deployment/evidence/RELIABILITY_2026-10-25.json). Responses are shortened examples from those runs; current web results and routing can vary. Citation IDs belong to each recorded request. The full answers include the other requested outputs and their evidence.

Recorded model names: **NVIDIA** = `nvidia/nemotron-3.5-super-vl-120b-a12b`; **Nebius** = `deepseek-ai/DeepSeek-V4-Flash-0731`; **Gemini** = `gemini-3.8-flash`. Every row also uses Request Planner on Nebius and Answer Reviewer on Gemini; the table lists the specialist routes.

| Sample call | Specialists used | Recorded models | Shortened recorded response |
| --- | --- | --- | --- |
| **Company research brief preset:** For NVIDIA FY2024 and FY2025: report revenue and calculate its growth; explain one filed growth driver; compare one materially rewritten export-control risk using a paragraph from each annual filing; and summarize one dated development from the last 90 days. Use before/after filing citations for the risk and separate web citations for news. Keep each part to one or two sentences. | Financial Data; Financial Analysis / Quant; Risk Summary; Filings Research; Current Developments | Financial Data: NVIDIA. The other four specialists: Nebius. | Revenue rises from $60.922 billion to $130.497 billion, or 114.20% `[F1][F2][C1]`. Export-control wording expands to Tier 2 countries and potential inventory charges under worldwide licensing requirements `[S256][S257]`. |
| **Full company review preset:** For AMD FY2024 and FY2025, show reported revenue and gross profit, calculate revenue growth and gross margin, explain the filed business drivers, compare one material change in annual risk disclosures, and research one dated development from the last 90 days. Keep filing evidence separate from current web evidence and cite every part. | Financial Data; Financial Analysis / Quant; Risk Summary; Filings Research; Current Developments | Financial Data: NVIDIA. The other four specialists: Nebius. | Revenue rises from $25.785 billion to $34.639 billion, or 34.34% `[F1][F3][C1]`. Gross margin is 49.35% in FY2024 and 49.52% in FY2025 `[C2][C3]`. |
| **Other company update preset:** recent developments at apple | Current Developments | Nebius | Web-only update, not filing-grounded. September 9, 2026: Apple's product event covers new iPhones, Apple Watch models, AirPods, and Siri capabilities, according to Wired and CBS News `[W3][W5]`. |
| Summarize one dated recent development at Microsoft from the last 90 days, with a source. | Current Developments | Nebius | Web-only update, not filing-grounded. October 22, 2026: Microsoft announces Copilot Studio capabilities including agent accounts, business process memory, and event or schedule triggers `[W2]`. |

Company research brief selects NVIDIA FY2024–FY2025; Full company review selects AMD FY2024–FY2025. Other company update fills the Apple question and leaves the filing controls unchanged. It demonstrates web research for a company outside the corpus; other public-company names can be entered directly. Select Research to submit any preset.

Each question is self-contained. Advanced scope enables optional company/year overrides; otherwise the question determines historical evidence; web research follows the timeframe in the question. No conversation is remembered between turns. Trading, personal portfolio advice, live market prices, and valuation are outside scope. Some reasonable questions still produce incomplete or failed answers; [recorded limitations](docs/milestones/deployment/evidence/PROBE_REVIEW.md) remain part of the evaluation.

## System design

A LangGraph supervisor delegates to five specialists with different prompts and tools. FastAPI serves one vanilla HTML/JavaScript page and streams answer tokens, routing decisions, agent activity, and citations through Server-Sent Events (SSE).

The canonical [agent table](docs/architecture.md#agents-and-tool-access) explains each role and its tools; Request Planner and Answer Reviewer are supporting stages.

Chroma contains 11,764 chunks from 46 verified documents. Local ONNX embeddings avoid a hosted embedding dependency. Generation routes across NVIDIA, Nebius, and an optional Gemini reviewer; provider, model, and reason appear on each agent card. [Architecture](docs/architecture.md) owns the graph, state, routing rules, retrieval settings, and failure handling.

## Cost estimate

These USD estimates use recorded October 24–25, 2026 runs. They are token-based estimates, not invoices or guaranteed prices. [Evaluation](docs/evaluation.md#provider-comparison-and-per-query-cost-2026-10-24) retains workloads and the pricing basis.

| Workload | Generation estimate per request | Additional retrieval cost |
| --- | ---: | --- |
| Greeting or scope reply | About $0.0005 | No Tavily call when no web task runs |
| Direct filing question | $0.009–$0.018 | Local embeddings and Chroma |
| Checked financial analysis | $0.004–$0.020 | Local observations and calculation execution |
| News or web-only update | $0.008–$0.016 | About 4–8 Tavily credits in the recorded local examples |
| Four-section risk comparison | $0.013–$0.064 | Extra credits if automatic live risk checks are enabled |
| Mixed public Cloud Run probe set, 55 attempts | $0.00380 median; $0.01402 mean; $0.10746 maximum | Web use varies; the set includes two rejected empty requests |

As a planning example, 100 requests at the recorded public-set mean would cost about **$1.40 in generation**. With one vCPU and 2 GiB in `us-west1`, request-based Cloud Run list rates give a baseline of **$0.000029 per billable second**: `$0.000024 + 2 × $0.0000025`. Assuming 30 billable seconds per isolated request adds about **$0.09 per 100 requests**, for approximately **$1.49 before Tavily and other charges**. Thirty seconds is an illustrative assumption, not a measured mean. Concurrency shares allocation; startup CPU boost and shutdown can add billable time.

Free allowances, promotional credits, and subscription fees are excluded, as are request fees, Artifact Registry storage, Secret Manager, builds, egress, and Tavily plan charges. Minimum zero permits scale-to-zero; stored images and secrets can still incur charges. Consult [Cloud Run pricing](https://cloud.google.com/run/pricing) and the [provider dashboards](docs/milestones/provider-routing/README.md#provider-dashboards) for current prices and usage.

The recorded price basis is Nebius $0.14/M input and $0.28/M output tokens; Gemini $0.75/M input and $3.75/M output through 2026-12-31; NVIDIA developer access has no recorded token charge and allows 40 requests/minute. Access terms can change. Large contexts, repeated tool rounds, retries, and answer rechecks increase cost. No application spend cutoff stops the hosted service. Set billing alerts and monitor provider accounts before large runs.

## Run locally

### Start from the submitted ZIP

Commands use PowerShell on Windows (PowerShell 7 also runs on other supported hosts), Python 3.13 and uv. Docker commands require Linux-container support. Extract the ZIP to a new directory and change into its root; Git is unnecessary. `SUBMISSION_REVISION.json` identifies the committed source and hashes every included payload file. The live address is supplied separately with the submission; the existing checkout stores it in ignored `.cloud-run-url`.

```powershell
Expand-Archive -LiteralPath submission.zip -DestinationPath company-research
Set-Location company-research
uv sync --locked
Copy-Item .env.example .env
uv run --locked python scripts/release_identity.py
uv run --locked python scripts/research.py ingest
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8080
```

Before starting the server, edit `.env` with `GENERATION_PROFILE=api`, your Nebius, NVIDIA and Tavily keys; Gemini review is optional. Local subscription development requires a separate authenticated Codex installation; the TA deployment uses provider keys only. No student credentials or private image access is required.

The archive supplies the `m2-v2` corpus prepared on 2026-10-25: 46 source identities, their selected originals, extracted texts/section/table metadata, SEC identity records, four Company Facts snapshots, and 11,764 active chunks with stable IDs/text/metadata. No historical runs or prebuilt Chroma collections are copied. Its corpus fingerprint is `970284235e0d647542d02ddd1327fd964a74ccb2b39b7a4f8b7dbaa92fda4176`. Ingest rebuilds embeddings/index locally from those texts; the pinned ONNX MiniLM model downloads on first use and has no hosted embedding API charge. A genuinely empty-index build on the measured Windows host takes about **18.17 minutes** with the ONNX artifact and package downloads already cached; other machines vary. [Release preparation evidence](docs/milestones/deployment/evidence/GRADING_READINESS.md#archive-reproduction) records the trial and its cache basis.

For a Git clone without prepared inputs, use the collection steps below. To reproduce originals from official URLs, use `data/source_inventory.json` and `scripts/collect_sources.py collect`; exact historical Company Facts snapshots supplied in the ZIP preserve the reported observation basis. Refreshing SEC data can change snapshots and must not be presented as the archived version. A fresh network-download duration is unavailable; no download timing is inferred from cached/offline preparation.

FY means fiscal year; GAAP means generally accepted accounting principles. A 10-K is an annual report, a 10-Q an interim quarterly report, and a 10-K/A an amendment to a specific annual filing. An amendment corrects its declared scope and does not replace all original financial observations.

### Start from a Git clone

Requirements: Python 3.13, [uv](https://docs.astral.sh/uv/), network access for initial source/model downloads, and generation credentials. Run commands from the repository root. Examples use PowerShell.

```powershell
uv sync --locked
Copy-Item .env.example .env
```

Edit the ignored `.env`. For the hosted profile, set `GENERATION_PROFILE=api` and supply `NEBIUS_API_KEY`, `NVIDIA_API_KEY`, and `TAVILY_API_KEY`. Add `GEMINI_API_KEY` for the independent small-input reviewer; without it Nebius reviews. Build the local data once:

```powershell
uv run --locked python scripts/collect_sources.py collect
uv run --locked python scripts/research.py ingest
uv run --locked python scripts/financials.py collect
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080`. The page loads while the research engine initializes. Timeline and agent cards show invocations; citations open the source inspector; Stop cancels the active request. Collection and ingestion generate ignored `data/corpus/`, `data/financials/`, and `chroma_index/` directories. The submission ZIP includes selected verified corpus inputs and financial snapshots; only the Chroma index is rebuilt locally. A Git clone downloads sources using the collection commands above.

Existing cached installations need `uv run --locked python scripts/collect_sources.py collect --offline`, then `uv run --locked python scripts/research.py ingest` and an application restart after the `m2-v2` section-boundary correction. Fresh collection uses the corrected extractor. The [reliability report](docs/milestones/deployment/evidence/RELIABILITY_2026-10-25.md) records current answer checks and timings; full five-specialist reports take longer than a single news lookup.

The API also accepts a bare question; company/year controls are optional:

```powershell
$body = @{question="What does AMD's FY2025 10-K/A amendment correct? Use filings only."} | ConvertTo-Json
$body | curl.exe -N http://127.0.0.1:8080/api/chat -H 'Content-Type: application/json' --data-binary '@-'
```

### Generation providers

The default local `GENERATION_PROFILE=codex` uses an authenticated Codex CLI subscription. The hosted `api` profile uses provider keys and never falls back to local CLI authentication. The browser Models control selects the profile per request. `/api/runtime` lists availability and model identities without keys. Exact hosted IDs are pinned in `src/provider_models.py` and documented in `.env.example`.

### Live Tavily

`TAVILY_API_KEY` enables live retrieval by default through Tavily Remote MCP using Streamable HTTP. Explicit no-web instructions suppress acquisition. Filings Research and Current Developments share `tavily_search`; the latter also extracts content. Risk Summary's automatic per-finding search is opt-in with `RISK_LIVE_CHECK=on`; its default is off. Caches and usage ledgers are per instance, advisory, and lost on replacement.

Each chat turn logs request and response JSON records to stdout, with answer text capped at 6,000 characters in the log. Cloud Run stores stdout in Cloud Logging. `REQUEST_LOG=off` disables these records. Keys are excluded from traces and logs; questions and answers can contain user-submitted information.

## Verification

```powershell
uv run --locked pytest -q tests
uv run --locked python scripts/collect_sources.py verify
```

Targeting `tests/` avoids collecting historical checkout copies under ignored `artifacts/`. Tests block default provider HTTP and Tavily acquisition. Source verification checks prepared originals and hashes. The final grading-readiness suite passes 450 tests plus four subtests; the earlier reliability release records 420 tests and four subtests. Its source repair, live answer checks, browser verification, and held-out RAGAS rerun are recorded in the linked reliability report. Earlier release records retain their 408-test, retrieval-equivalence, streaming, cancellation, and concurrent-request baselines. [Evaluation](docs/evaluation.md) separates fixtures, local subscription, Docker, hosted workers, and Cloud Run. Successful transport does not establish complete or correct answers to every query.

### Static filing RAGAS

RAGAS evaluates the same Research worker on fixed source-reviewed questions with web disabled. Local Codex judging and ONNX embeddings require no hosted judge/embedding key. Capture and scoring are separate:

`uv sync --locked` includes the exact evaluation group pinned in `uv.lock`. For a pip environment, install `requirements.txt` followed by `requirements-evaluation.txt` (exact RAGAS, LangChain evaluation adapters, and their dependencies); the Docker runtime installs only `requirements.txt`.

```powershell
uv run --locked python scripts/evaluate_ragas.py capture --dataset tests/fixtures/ragas_development.json --output artifacts/ragas/development.json
uv run --locked python scripts/evaluate_ragas.py score --dataset tests/fixtures/ragas_development.json --capture artifacts/ragas/development.json --output artifacts/ragas/development-scores.json
```

[Evaluation](docs/evaluation.md#reproduction-and-verification) links captures, metric definitions, the published held-out set, reference erratum, and arithmetic replay. Published questions are regression cases; further tuning requires a fresh held-out set.

## Container image and Cloud Run

This recipe targets a TA-owned GCP project using placeholder identifiers and the TA's provider credentials. It builds locally from source and uses Secret Manager; no existing private image, project, billing identifier, or service-account JSON key is required. The account-specific helpers under `deploy/` reproduce the original deployment and are not used here.

Prerequisites: authenticated [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), Docker with Linux containers, a billing-enabled project, and prepared data from **Run locally**. The deploying identity needs permission to enable APIs, create the repository/runtime identity/secrets, deploy Cloud Run, grant public invocation, and act as the runtime identity. Organization policies must permit a public service.

### 1. Select a project and provision resources

Use a project controlled by the deployer. For a new project, run `gcloud projects create YOUR_GCP_PROJECT_ID` and attach its billing account in Cloud Billing before continuing. Replace the placeholder below; the remaining names are examples.

```powershell
$projectId = 'YOUR_GCP_PROJECT_ID'
$region = 'us-west1'
$repository = 'company-research'
$service = 'company-research'
$runtimeName = 'research-runtime'
$runtimeAccount = "$runtimeName@$projectId.iam.gserviceaccount.com"
$useGemini = $true

gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com --project $projectId --quiet
gcloud artifacts repositories create $repository --repository-format=docker --location $region --project $projectId --quiet
gcloud iam service-accounts create $runtimeName --display-name='Company research runtime' --project $projectId --quiet
```

On later releases, reuse the repository, runtime identity, and secrets. Configure a Cloud Billing budget alert before sharing the URL. Alerts notify; they do not enforce a spending cap.

### 2. Store provider keys in Secret Manager

Open [Secret Manager](https://console.cloud.google.com/security/secret-manager) in the selected project. Create secrets named `NEBIUS_API_KEY`, `NVIDIA_API_KEY`, and `TAVILY_API_KEY`, entering the deployer's key values through the console. With `$useGemini = $true`, also create `GEMINI_API_KEY`. Set `$useGemini = $false` to use Nebius review and omit that fourth secret. Reuse existing secrets on later deployments; rotate a key by adding a new secret version.

Grant the runtime identity access on each secret and assemble references:

```powershell
$secretNames = @('NEBIUS_API_KEY', 'NVIDIA_API_KEY', 'TAVILY_API_KEY')
if ($useGemini) { $secretNames += 'GEMINI_API_KEY' }
foreach ($name in $secretNames) {
    gcloud secrets add-iam-policy-binding $name --member "serviceAccount:$runtimeAccount" --role roles/secretmanager.secretAccessor --project $projectId --quiet
}
$secretBindings = ($secretNames | ForEach-Object { "${_}=${_}:latest" }) -join ','
$reviewProvider = if ($useGemini) { 'gemini' } else { 'nebius' }
```

These commands contain secret names, not values. [Cloud Run secret configuration](https://docs.cloud.google.com/run/docs/configuring/services/secrets) describes runtime access. Keep `.env`, CLI login files, exported credentials, and credential-bearing output outside Git and the submission.

### 3. Build and deploy

The standard Dockerfile builds from current source and prepared runtime data, downloads the checksum-verified embedding model during the build, and runs as a non-root user. Its allowlist excludes `.env`, local credentials, logs, and development environments. Runtime requires environment variables, without host mounts or embedding-model downloads.

```powershell
$release = (uv run --locked python scripts/release_identity.py --short).Trim()
$image = "$region-docker.pkg.dev/$projectId/$repository/${service}:$release"
docker build --platform linux/amd64 -t $image .
gcloud auth configure-docker "$region-docker.pkg.dev" --project $projectId --quiet
docker push $image
gcloud run deploy $service --project $projectId --region $region --image $image --service-account $runtimeAccount --allow-unauthenticated --memory 2Gi --cpu 1 --concurrency 4 --timeout 900 --min-instances 0 --max-instances 1 --cpu-throttling --set-env-vars "GENERATION_PROFILE=api,RISK_LIVE_CHECK=off,REVIEW_PROVIDER=$reviewProvider,REVIEW_GEMINI_MAX_INPUT_TOKENS=15000" --set-secrets $secretBindings --format='value(status.url)' --quiet | Set-Content -LiteralPath .cloud-run-url
```

Only Secret Manager references enter the deployment arguments; credentials are not baked into the image. Two GiB covers the observed approximately 1.1 GiB memory samples. Concurrency four supports overlapping HTTP requests; the application admits two worker turns per process. Maximum one instance keeps temporary inspection links on their creating instance while it lives. Minimum zero retains platform cold-start latency.

The recipe uses the same build, secret-binding, and service-configuration pattern as the measured release. Its syntax and source references are checked; a second-project provisioning run is not claimed. Historical deployment details and measured limits remain in [M14](docs/milestones/deployment/README.md).

### 4. Verify and operate

```powershell
New-Item -ItemType Directory -Force artifacts/deployment
$serviceUrl = (Get-Content -LiteralPath .cloud-run-url -Raw).Trim()
Invoke-RestMethod "$serviceUrl/api/runtime"
uv run --locked python deploy/startup_checks.py --repeats 1 --output artifacts/deployment/startup.json
uv run --locked python deploy/browser_check.py --headless --output-dir artifacts/deployment/browser
```

The startup check prepares the engine without generation. The browser check makes hosted requests, inspects citations/routing, and exercises Stop; provider charges can apply. The browser tools require installed Google Chrome. Ask a fresh filing question and a dated current-development question, then inspect providers, reasons, citations, and terminal status. Record cold and warm observations separately.

The production entry point is `main:app`; temporary RAGAS measurement routes are excluded. Usage ledgers, Tavily snapshots, and Quant downloads are per-instance files lost on replacement. The application claims no durable conversation memory. Request-held initialization supplies CPU during warmup under request-based billing.

Monitor Cloud Logging for errors, Cloud Monitoring for startup/memory, and provider dashboards for spend. Roll back with `gcloud run services update-traffic SERVICE --to-revisions REVISION=100 --region REGION --project PROJECT`. Billing alerts and instance limits do not cap provider charges. Remove the TA service and unused images/secrets when verification is complete.

## Submission archive

The assignment requires the public URL, source ZIP, architecture, evaluation, README, and a 200–300-word personal process log. [Submission checklist](docs/submission.md) maps each item to its file and remaining action. The working checkout has Rylan Wade's draft reflection for review. Archives contain only the committed process log; final approval and committing his text remain required.

Commit final edits before exporting: the exporter reads `git archive HEAD`, so uncommitted changes are excluded.

```powershell
uv run --locked python scripts/export_submission.py
```

This writes `artifacts/submission.zip` and `artifacts/submission.manifest.json`. It includes tracked source, documentation, `requirements.txt`, `.env.example`, and `PROCESS_LOG.md`; it also includes selected current originals, prepared texts/details, financial snapshots, active chunk text/metadata, and `SUBMISSION_REVISION.json`. It excludes secrets, `AI_TRANSCRIPT.md`, caches, old corpus runs, inactive indexes, local artifacts, and Chroma vectors. Rebuild the active index with the archive setup below. Submit the final ZIP and public URL through Brightspace; its deadline is listed there.
