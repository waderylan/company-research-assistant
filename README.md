# Public-Company Research Assistant

This assistant combines three company-research tasks in one cited answer: what the filings say, whether the numbers support the explanation, and what happened afterward. It compares disclosures, retrieves reported financial observations, runs checked calculations, and adds dated web research when requested.

It serves finance students, junior analysts, and self-directed investors researching semiconductor stocks: NVIDIA, AMD, Intel, and Qualcomm. Filings cover FY2024–FY2025 for all four and FY2026 for NVIDIA; other public companies receive labeled web-only updates. The [coverage record](docs/project.md) lists fiscal dates and source boundaries.

Filing citations open source passages; financial citations open reported observations; calculation links open frozen inputs, code, results, and downloads. An answer reviewer checks requested outputs and removes unsupported claims. Missing evidence produces an explicit partial answer.

The [documentation map](docs/README.md) links architecture, evaluation, and submission requirements.

## Research workflows

Calls and responses below abbreviate [public checks from October 25, 2026](docs/milestones/deployment/evidence/RELIABILITY_2026-10-25.json). Citation IDs belong to those requests; web results and routing can vary.

Recorded models: **NVIDIA** = `nvidia/nemotron-3.5-super-vl-120b-a12b`; **Nebius** = `deepseek-ai/DeepSeek-V4-Flash-0731`; **Gemini** = `gemini-3.8-flash`. Each row also uses Nebius planning and Gemini review; the table lists specialist routes.

| Sample call | Specialists used | Recorded models | Shortened recorded response |
| --- | --- | --- | --- |
| **Company research brief preset:** Compare NVIDIA FY2024–FY2025 revenue and growth; explain one filed driver; quote before/after export-control risk paragraphs; summarize one dated development from the last 90 days. Cite filings and web evidence separately; keep each part to one or two sentences. | Financial Data; Financial Analysis / Quant; Risk Summary; Filings Research; Current Developments | Financial Data: NVIDIA. Other specialists: Nebius. | Revenue rises from $60.922 billion to $130.497 billion, or 114.20% `[F1][F2][C1]`. Export-control wording expands to Tier 2 countries and potential inventory charges under worldwide licensing requirements `[S256][S257]`. |
| **Full company review preset:** Compare AMD FY2024–FY2025 revenue, gross profit, revenue growth, and gross margin; explain filed drivers; compare one annual risk change; research one dated development from the last 90 days. Cite each part, separating filings from web evidence. | Financial Data; Financial Analysis / Quant; Risk Summary; Filings Research; Current Developments | Financial Data: NVIDIA. Other specialists: Nebius. | Revenue rises from $25.785 billion to $34.639 billion, or 34.34% `[F1][F3][C1]`. Gross margin is 49.35% in FY2024 and 49.52% in FY2025 `[C2][C3]`. |
| **Other company update preset:** recent developments at apple | Current Developments | Nebius | Web-only update, not filing-grounded. September 9, 2026: Apple's product event covers new iPhones, Apple Watch models, AirPods, and Siri capabilities, according to Wired and CBS News `[W3][W5]`. |
| Summarize one dated recent development at Microsoft from the last 90 days, with a source. | Current Developments | Nebius | Web-only update, not filing-grounded. October 22, 2026: Microsoft announces Copilot Studio capabilities including agent accounts, business process memory, and event or schedule triggers `[W2]`. |

Company research brief selects NVIDIA FY2024–FY2025; Full company review selects AMD FY2024–FY2025. Other company update fills the Apple question without changing filing controls. Enter other public-company names directly. Select Research to submit.

Each question is self-contained, with no conversation memory. Advanced scope optionally overrides company/year selection; web research follows the question's timeframe. Trading, personal portfolio advice, live prices, and valuation are outside scope. Reasonable questions can still fail or remain incomplete; see [recorded limitations](docs/milestones/deployment/evidence/PROBE_REVIEW.md).

## System design

A LangGraph supervisor delegates to five specialists with distinct prompts and tools. FastAPI serves one vanilla HTML/JavaScript page, streaming answer tokens, routing decisions, activity, and citations through Server-Sent Events (SSE).

The [agent table](docs/architecture.md#agents-and-tool-access) defines roles and tools; Request Planner and Answer Reviewer are supporting stages.

Chroma holds 11,764 chunks from 46 verified documents, using local ONNX embeddings. Generation routes across NVIDIA, Nebius, and optional Gemini review; agent cards show provider, model, and reason. [Architecture](docs/architecture.md) documents state, routing, retrieval, and failure handling.

## Cost estimate

These token-based USD estimates come from October 24–25, 2026 runs, not invoices or guaranteed prices. [Recorded usage](docs/milestones/deployment/evidence/USAGE.md) preserves the cost basis; [evaluation](docs/evaluation.md#cost-per-query) gives per-query Cloud Run measurements.

| Workload | Generation estimate per request | Additional retrieval cost |
| --- | ---: | --- |
| Greeting or scope reply | About $0.0005 | No Tavily call when no web task runs |
| Direct filing question | $0.009–$0.018 | Local embeddings and Chroma |
| Checked financial analysis | $0.004–$0.020 | Local observations and calculation execution |
| News or web-only update | $0.008–$0.016 | About 4–8 Tavily credits in the recorded local examples |
| Four-section risk comparison | $0.013–$0.064 | Extra credits if automatic live risk checks are enabled |
| Mixed public Cloud Run probe set, 55 attempts | $0.00380 median; $0.01402 mean; $0.10746 maximum | Web use varies; the set includes two rejected empty requests |

For 100 requests at the recorded public-set mean, generation costs about **$1.40**. One vCPU and 2 GiB in `us-west1` costs **$0.000029 per billable second** at the recorded request-based list rates. Assuming 30 seconds per isolated request adds **$0.09**, totaling **$1.49 before Tavily and other charges**. The 30-second assumption is illustrative; concurrency shares allocation, while startup boost and shutdown can add billable time.

Estimates exclude free allowances, credits, subscriptions, request fees, image storage, secrets, builds, egress, and Tavily charges. Scale-to-zero does not eliminate storage charges. Check [Cloud Run pricing](https://cloud.google.com/run/pricing) and [provider dashboards](docs/milestones/provider-routing/README.md#provider-dashboards) before budgeting.

Recorded rates: Nebius $0.14/M input and $0.28/M output; Gemini $0.75/M input and $3.75/M output through 2026-12-31; NVIDIA developer access has no recorded token charge and allows 40 requests/minute. Terms can change. Context size, tool rounds, and retries increase cost. The service has no spend cutoff; set billing alerts and monitor usage.

## Run locally

### Start from the submitted ZIP

Use Python 3.13, [uv](https://docs.astral.sh/uv/), and PowerShell (PowerShell 7 supports other hosts); Docker requires Linux containers. Extract into a new directory; Git is unnecessary. `SUBMISSION_REVISION.json` identifies the source revision and payload hashes. The submission supplies the live URL separately; `.cloud-run-url` stores it locally.

```powershell
Expand-Archive -LiteralPath submission.zip -DestinationPath company-research
Set-Location company-research
uv sync --locked
Copy-Item .env.example .env
uv run --locked python scripts/release_identity.py
uv run --locked python scripts/research.py ingest
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8080
```

Before starting the server, set `GENERATION_PROFILE=api` and your provider keys in `.env` as described under **Generation providers**. TA setup uses its own credentials and builds from source.

The archive supplies corpus `m2-v2`, prepared 2026-10-25: 46 source identities and selected originals, extracted texts/section/table metadata, SEC identity records, four Company Facts snapshots, and 11,764 active chunks with stable IDs/text/metadata. Fingerprint: `970284235e0d647542d02ddd1327fd964a74ccb2b39b7a4f8b7dbaa92fda4176`. Ingest rebuilds the omitted Chroma index locally; the pinned ONNX MiniLM model downloads on first use with no hosted embedding charge. An empty-index build takes **18.17 minutes** on the measured Windows host with model/package downloads cached; other machines vary. [Reproduction evidence](docs/milestones/deployment/evidence/GRADING_READINESS.md#archive-reproduction) records the conditions.

The Git-clone steps below download originals from official URLs in `data/source_inventory.json`. The ZIP preserves historical Company Facts snapshots; refreshing SEC data can change their observation basis. Fresh network-download time has not been measured.

FY means fiscal year; GAAP means generally accepted accounting principles. A 10-K is annual, a 10-Q interim quarterly, and a 10-K/A an annual-filing amendment. Amendments correct only their declared scope.

### Start from a Git clone

Use the same Python/uv prerequisites, with network access for initial downloads. Run from the repository root:

```powershell
uv sync --locked
Copy-Item .env.example .env
```

Configure the ignored `.env` under **Generation providers**, then collect data and start the server:

```powershell
uv run --locked python scripts/collect_sources.py collect
uv run --locked python scripts/research.py ingest
uv run --locked python scripts/financials.py collect
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080`; the page loads while the engine initializes. Timeline/cards show invocations, citations open the inspector, and Stop cancels requests. Collection generates ignored `data/corpus/`, `data/financials/`, and `chroma_index/` directories; ZIP setup rebuilds only the index.

Older cached installations need `uv run --locked python scripts/collect_sources.py collect --offline`, then ingest and restart for the `m2-v2` section-boundary correction. Fresh collection includes it. The [reliability report](docs/milestones/deployment/evidence/RELIABILITY_2026-10-25.md) records answer checks and timings.

Company/year controls are optional in API requests:

```powershell
$body = @{question="What does AMD's FY2025 10-K/A amendment correct? Use filings only."} | ConvertTo-Json
$body | curl.exe -N http://127.0.0.1:8080/api/chat -H 'Content-Type: application/json' --data-binary '@-'
```

### Generation providers

The authenticated Codex subscription (`GENERATION_PROFILE=codex`, the local default) supported inexpensive development experiments before switching to API models. This profile requires a separately installed, authenticated Codex CLI. For `GENERATION_PROFILE=api`, set `NEBIUS_API_KEY`, `NVIDIA_API_KEY`, and `TAVILY_API_KEY`; optional `GEMINI_API_KEY` enables small-input review, otherwise Nebius reviews. Deployment uses API keys only. The Models control selects a profile per request; `/api/runtime` lists availability. Exact IDs are pinned in `src/provider_models.py` and `.env.example`.

### Live Tavily

`TAVILY_API_KEY` enables Tavily Remote MCP over Streamable HTTP; no-web instructions suppress acquisition. Filings Research and Current Developments share `tavily_search`; the latter also extracts pages. Risk Summary's per-finding searches require `RISK_LIVE_CHECK=on` (default off). Caches and advisory usage ledgers are per instance, lost on replacement.

Turns log request/response JSON to stdout, captured by Cloud Logging; logged answers stop at 6,000 characters. `REQUEST_LOG=off` disables these records. Logs exclude keys but include user questions and answers.

## Verification

```powershell
uv run --locked pytest -q tests
uv run --locked python scripts/collect_sources.py verify
```

Target `tests/` to avoid historical checkouts under `artifacts/`. Tests block provider HTTP and Tavily; source verification checks originals and hashes. [Evaluation](docs/evaluation.md) separates local, Docker, hosted-worker, and Cloud Run results. Passing tests or HTTP requests do not establish universal answer correctness.

### Static filing RAGAS

RAGAS evaluates Research on fixed source-reviewed questions with web disabled. Local Codex judging and ONNX embeddings need no hosted judge/embedding key. Capture and scoring run separately:

`uv sync --locked` installs pinned evaluation dependencies. With pip, install `requirements.txt`, then `requirements-evaluation.txt`; Docker installs only runtime requirements.

```powershell
uv run --locked python scripts/evaluate_ragas.py capture --dataset tests/fixtures/ragas_development.json --output artifacts/ragas/development.json
uv run --locked python scripts/evaluate_ragas.py score --dataset tests/fixtures/ragas_development.json --capture artifacts/ragas/development.json --output artifacts/ragas/development-scores.json
```

[Evaluation](docs/evaluation.md#reproduction-and-verification) links captures, metrics, held-out questions, the reference erratum, and arithmetic replay. Published questions are regression cases; further tuning needs fresh held-out questions.

## Container image and Cloud Run

This recipe builds from source in a TA-owned GCP project using its provider credentials and Secret Manager. No private image or service-account JSON key is required. Account-specific helpers under `deploy/` reproduce the original release separately.

Prerequisites: authenticated [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), Docker with Linux containers, a billing-enabled project, and prepared data from **Run locally**. The deploying identity needs permission to enable APIs, create the repository/runtime identity/secrets, deploy Cloud Run, grant public invocation, and act as the runtime identity. Organization policies must permit a public service.

### 1. Select a project and provision resources

For a new project, run `gcloud projects create YOUR_GCP_PROJECT_ID` and attach billing in Cloud Billing. Replace the project placeholder below; other names are examples.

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

In the project's [Secret Manager](https://console.cloud.google.com/security/secret-manager), create `NEBIUS_API_KEY`, `NVIDIA_API_KEY`, and `TAVILY_API_KEY` using your keys. With `$useGemini = $true`, add `GEMINI_API_KEY`; otherwise set it false for Nebius review. Reuse secrets on later deployments; rotate keys by adding versions.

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

The Dockerfile packages source, prepared data, and a checksum-verified embedding model, then runs as a non-root user. Its allowlist excludes credentials, logs, and development environments. Runtime needs environment variables, without host mounts or model downloads.

```powershell
$release = (uv run --locked python scripts/release_identity.py --short).Trim()
$image = "$region-docker.pkg.dev/$projectId/$repository/${service}:$release"
docker build --platform linux/amd64 -t $image .
gcloud auth configure-docker "$region-docker.pkg.dev" --project $projectId --quiet
docker push $image
gcloud run deploy $service --project $projectId --region $region --image $image --service-account $runtimeAccount --allow-unauthenticated --memory 2Gi --cpu 1 --concurrency 4 --timeout 900 --min-instances 0 --max-instances 1 --cpu-throttling --set-env-vars "GENERATION_PROFILE=api,RISK_LIVE_CHECK=off,REVIEW_PROVIDER=$reviewProvider,REVIEW_GEMINI_MAX_INPUT_TOKENS=15000" --set-secrets $secretBindings --format='value(status.url)' --quiet | Set-Content -LiteralPath .cloud-run-url
```

Deployment passes secret references, not credentials. Two GiB covers observed memory samples of about 1.1 GiB. Concurrency four supports overlapping requests; the app admits two worker turns per process. Maximum one instance keeps inspection links on their creating instance; minimum zero permits cold starts.

This follows the measured release's build, secret, and service configuration. Syntax/source references are checked; a second-project deployment has not been performed. [M14](docs/milestones/deployment/README.md) records historical measurements and limits.

### 4. Verify and operate

```powershell
New-Item -ItemType Directory -Force artifacts/deployment
$serviceUrl = (Get-Content -LiteralPath .cloud-run-url -Raw).Trim()
Invoke-RestMethod "$serviceUrl/api/runtime"
uv run --locked python deploy/startup_checks.py --repeats 1 --output artifacts/deployment/startup.json
uv run --locked python deploy/browser_check.py --headless --output-dir artifacts/deployment/browser
```

Startup checks prepare the engine without generation. Browser checks require Google Chrome and make billable hosted requests, inspecting citations, routing, and Stop. Ask fresh filing and current-development questions; inspect providers, reasons, citations, and terminal status. Record cold/warm observations separately.

Production uses `main:app`, excluding temporary RAGAS routes. Ledgers, Tavily snapshots, and Quant downloads are lost on instance replacement; the app retains no conversation memory. Request-held initialization supplies warmup CPU under request-based billing.

Monitor Cloud Logging for errors, Cloud Monitoring for startup/memory, and provider dashboards for spend. Roll back with `gcloud run services update-traffic SERVICE --to-revisions REVISION=100 --region REGION --project PROJECT`. Billing alerts and instance limits do not cap provider charges. Remove the TA service and unused images/secrets when verification is complete.

## Submission archive

The [submission checklist](docs/submission.md) maps required deliverables: public URL, source ZIP, architecture, evaluation, README, and a 200–300-word [personal process log](PROCESS_LOG.md). The reflection is finalized.

Commit final edits before exporting: the exporter reads `git archive HEAD`, so uncommitted changes are excluded.

```powershell
uv run --locked python scripts/export_submission.py
```

This writes `artifacts/submission.zip` and `artifacts/submission.manifest.json`, containing tracked source/docs, pinned requirements, `.env.example`, the process log, selected originals, prepared texts/metadata, financial snapshots, active chunks, and `SUBMISSION_REVISION.json`. It excludes secrets, `AI_TRANSCRIPT.md`, caches, historical runs, local artifacts, and Chroma vectors. Rebuild the index using ZIP setup above. Submit the ZIP and public URL through Brightspace by its listed deadline.
