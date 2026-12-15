> Archived course README. Grading is complete. This page preserves the previous README, including submission details and recorded deployment statements. See [README.md](README.md) for the portfolio overview and current demo status.

# Public-Company Research Assistant

This assistant combines three company-research tasks in one cited answer: what the filings say, whether the numbers support the explanation, and what happened afterward. It compares disclosures, retrieves reported financial observations, runs checked calculations, and adds dated web research when requested.

It serves finance students, junior analysts, and self-directed investors researching semiconductor stocks: NVIDIA, AMD, Intel, and Qualcomm. Filings cover FY2024–FY2025 for all four and FY2026 for NVIDIA. It also answers questions about current developments at other public companies, with cited web-only research. The [coverage record](docs/project.md) lists fiscal dates and source boundaries.

Filing citations open source passages; financial citations open reported observations; calculation links open frozen inputs, code, results, and downloads. An answer reviewer checks requested outputs and removes unsupported claims. Missing evidence produces an explicit partial answer.

The [documentation map](docs/README.md) links architecture, evaluation, and submission requirements.

## Research workflows

The [deployment record](docs/milestones/deployment/README.md#deployment) identifies the hosted image used for evaluation. Each request includes semantic planning and answer review; the [routing table](docs/architecture.md#generation-routing) defines provider selection.

| Example question | Specialists | Output |
| --- | --- | --- |
| What does AMD's FY2025 10-K/A correct? Use filings only. | Filings Research | The transposed Client revenue drivers: 15% unit-shipment growth and 31% average-selling-price growth. |
| Report NVIDIA FY2024/FY2025 revenue and calculate growth. Use annual filings only. | Financial Data; Financial Analysis / Quant | $60.922B and $130.497B revenue, 114.20% growth, cited inputs and checked downloads. |
| Compare one material change in Intel's FY2024/FY2025 annual risks. Quote both versions; do not browse. | Risk Summary | Source-supported before/after quotations and a distinction between changed wording and new exposure. |
| Explain AMD's filed correction, check for an official update, and summarize one dated recent development. | Filings Research; Current Developments | Filing and web evidence with separate source identities and explicit gaps. |

Company research brief asks about NVIDIA FY2024–FY2025 and requests all five specialists. Full company review asks about AMD FY2024–FY2025. Other company update fills an Apple question for labeled web-only research. Presets fill only the question; select Research to submit.

Each question is self-contained, with no conversation memory. The question determines company and fiscal-year scope; the interface displays the interpreted scope without manual filters. Web research follows the question's dates. Trading, personal portfolio advice, live prices and valuation are outside scope. [Evaluation](docs/evaluation.md#behavior-checks-and-limits) records current answer-quality limits.

## System design

A LangGraph supervisor delegates to five specialists with distinct prompts and tools. FastAPI serves one vanilla HTML/JavaScript page, streaming answer tokens, routing decisions, activity, and citations through Server-Sent Events (SSE).

The [agent table](docs/architecture.md#agents-and-tool-access) defines roles and tools; Request Planner and Answer Reviewer are supporting stages.

Chroma holds 11,764 chunks from 46 verified documents, using local ONNX embeddings. Generation routes across NVIDIA, Nebius, and optional Gemini review; agent cards show provider, model, and reason. [Architecture](docs/architecture.md) documents state, routing, retrieval, and failure handling.

## Cost estimate

[Evaluation](docs/evaluation.md#cost-per-query) owns measured per-query generation estimates and the provider comparison. Local ONNX embeddings and Chroma have no hosted embedding charge. Uncached Tavily calls reserve about two credits each; web-heavy questions cost more than filing-only requests.

The token estimator uses Nebius at $0.14/M input and $0.28/M output, Gemini at $0.75/M input and $3.75/M output through 2026-12-31, and NVIDIA developer access at zero token charge with 40 requests/minute. Context size, tool rounds and retries increase cost. These are configured estimation rates, not invoices or guaranteed access terms.

Cloud Run, images, secrets, builds, storage, egress and subscriptions are additional costs. Scale-to-zero does not remove storage charges. Check [Cloud Run pricing](https://cloud.google.com/run/pricing) and [provider dashboards](docs/milestones/provider-routing/README.md#provider-dashboards). The application has no spend cutoff; monitor usage and configure billing alerts.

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

To create the dataset from scratch, run `scripts/collect_sources.py collect`. It downloads the source documents listed in `data/source_inventory.json`, extracts their text and metadata, and saves the prepared corpus in `data/corpus/`. Then run `scripts/research.py ingest` to split the text into chunks, generate vectors with the local MiniLM embedding model, and store them in `chroma_index/` for semantic search. The model downloads automatically on first use. `scripts/financials.py collect` separately downloads the SEC financial data used by the Financial Data agent. The submitted ZIP already includes the prepared corpus and financial snapshots, so ZIP users only need the ingest step.

Configure the ignored `.env` under **Generation providers**, then create the dataset, build the index, and start the server:

```powershell
uv run --locked python scripts/collect_sources.py collect
uv run --locked python scripts/research.py ingest
uv run --locked python scripts/financials.py collect
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080`; the page loads while the engine initializes. Timeline/cards show invocations, citations open the inspector, and Stop cancels requests. Collection generates ignored `data/corpus/`, `data/financials/`, and `chroma_index/` directories; ZIP setup rebuilds only the index.

`uv run --locked python scripts/collect_sources.py collect --offline` prepares cached originals with the `m2-v2` extractor. Run ingest and restart after changing prepared sources.

Company/year controls are optional in API requests:

```powershell
$body = @{question="What does AMD's FY2025 10-K/A amendment correct? Use filings only."} | ConvertTo-Json
$body | curl.exe -N http://127.0.0.1:8080/api/chat -H 'Content-Type: application/json' --data-binary '@-'
```

### Generation providers

The authenticated Codex subscription (`GENERATION_PROFILE=codex`, the local default) supported inexpensive development experiments before switching to API models. This profile requires a separately installed, authenticated Codex CLI. For `GENERATION_PROFILE=api`, set `NEBIUS_API_KEY`, `NVIDIA_API_KEY`, and `TAVILY_API_KEY`; optional `GEMINI_API_KEY` enables small-input review, otherwise Nebius reviews. Deployment uses API keys only. The Models control selects a profile per request; `/api/runtime` lists availability. Exact IDs are pinned in `src/provider_models.py` and `.env.example`.

**Late model change (2026-10-30, after submission):** Nebius deprecates `deepseek-ai/DeepSeek-V4-Flash-0731` on Token Factory Serverless on 2026-11-09. The Nebius model is now `deepseek-ai/DeepSeek-V4.1-Flash-1017`, Nebius's recommended replacement, and the deployed service runs it. Only the model ID changed: routing, prompts, limits and cost-estimate prices are unchanged, so Nebius cost estimates use the old model's prices. The evaluation results and documentation elsewhere in this repository were recorded with, and still name, `DeepSeek-V4-Flash-0731`.

### Live Tavily

`TAVILY_API_KEY` enables Tavily Remote MCP over Streamable HTTP; no-web instructions suppress acquisition. Filings Research and Current Developments share `tavily_search`; the latter also extracts pages. Risk Summary's per-finding searches require `RISK_LIVE_CHECK=on` (default off). Caches and advisory usage ledgers are per instance, lost on replacement.

Turns log request/response JSON to stdout, captured by Cloud Logging; logged answers stop at 6,000 characters. `REQUEST_LOG=off` disables these records. Logs exclude keys but include user questions and answers.

## Verification

```powershell
uv run --locked pytest -q tests
uv run --locked python scripts/collect_sources.py verify
```

Target `tests/` to avoid historical checkouts under `artifacts/`. Tests block provider HTTP and Tavily; source verification checks originals and hashes. [Evaluation](docs/evaluation.md) reports static RAGAS and deployed API measurements with their scopes. Passing tests or HTTP requests do not establish universal answer correctness.

### Static filing RAGAS

RAGAS evaluates Research on fixed source-reviewed questions with web disabled. Local Codex judging and ONNX embeddings need no hosted judge/embedding key. Capture and scoring run separately:

`uv sync --locked` installs pinned evaluation dependencies. With pip, install `requirements.txt`, then `requirements-evaluation.txt`; Docker installs only runtime requirements.

```powershell
uv run --locked python scripts/evaluate_ragas.py capture --dataset tests/fixtures/ragas_heldout.json --output artifacts/ragas/capture.json
uv run --locked python scripts/evaluate_ragas.py score --dataset tests/fixtures/ragas_heldout.json --capture artifacts/ragas/capture.json --reference-errata tests/fixtures/ragas_reference_errata.json --output artifacts/ragas/scores.json
```

[Evaluation](docs/evaluation.md#reproduction-and-verification) links captures, metrics, held-out questions, the reference erratum, and arithmetic replay. Published questions are regression cases; further tuning needs fresh held-out questions.

## Container image and Cloud Run

This recipe builds from source in a TA-owned GCP project using its provider credentials and Secret Manager. No private image or service-account JSON key is required. Helpers under `deploy/` support deployment verification and measurement.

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

This recipe uses the branch's runtime configuration. Syntax and source references are checked; provisioning a separate TA-owned project remains an unperformed check. [Deployment](docs/milestones/deployment/README.md) owns the active revision and operating limits.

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

The [submission checklist](docs/submission.md) maps required deliverables: public URL, source ZIP, architecture, evaluation, README, and the [personal process log](PROCESS_LOG.md). The reflection is finalized.

Commit final edits before exporting: the exporter reads `git archive HEAD`, so uncommitted changes are excluded.

```powershell
uv run --locked python scripts/export_submission.py
```

This writes `artifacts/submission.zip` and `artifacts/submission.manifest.json`, containing tracked source/docs, pinned requirements, `.env.example`, the process log, selected originals, prepared texts/metadata, financial snapshots, active chunks, and `SUBMISSION_REVISION.json`. It excludes secrets, `AI_TRANSCRIPT.md`, caches, historical runs, local artifacts, and Chroma vectors. Rebuild the index using ZIP setup above. Submit the ZIP and public URL through Brightspace by its listed deadline.
