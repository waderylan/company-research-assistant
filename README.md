# Public-Company Research Assistant

Rylan Wade's CSCI 599 Assignment 2 project. The local application answers cited filing questions, checks consolidated GAAP figures and calculations, and researches dated current developments for NVIDIA, AMD, Intel, and Qualcomm. All four cover FY2024–FY2025; NVIDIA also covers FY2026. [Documentation map](docs/README.md) links the current scope, architecture, milestones, evidence, and assignment.

## Run locally

Requirements: Python 3.13, [uv](https://docs.astral.sh/uv/), network access for initial source/model downloads, and either an authenticated Codex CLI (`codex login`) or the API provider setup below.

```powershell
uv sync --locked
uv run --locked python scripts/collect_sources.py collect
uv run --locked python scripts/research.py ingest
uv run --locked python scripts/financials.py collect
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080`, select companies and up to three fiscal years, and ask a self-contained question. Fiscal years select historical filings and numbers; current web research uses the timeframe in the question. The page streams answers, a requested-output checklist, inspectable citations, and checked analysis artifacts. Activity shows each agent call in color with its status and duration. Expand Timeline or select a call to inspect its task, model, tools, and sources. [Architecture](docs/architecture.md#http-browser-and-local-container) defines the activity contract. Local data and generated outputs are ignored by Git. `uv run --locked python scripts/collect_sources.py verify` checks downloaded originals.

Try:

- “What has happened at the selected companies since their latest filings? Cite dated sources.”
- “What has happened with Qualcomm lately?” Select QCOM; ordinary recent questions use the last 90 days.
- “Explain Qualcomm's revenue change from the filings, then research how outside commentators reacted.” Select QCOM and FY2024–FY2025; the answer separates filing drivers from reactions around the selected annual release.
- “Compare reactions to Qualcomm's FY2024 and FY2025 results, then tell me what's new lately.” Select both years; each research output retains its own timeframe.
- “Is the export-control risk in the latest annual filing still current? Check for an official update.” This example preserves the selected companies.
- “Compare Qualcomm's customer-concentration risk between FY2024 and FY2025.” Select QCOM and both years. Risk Summary uses filing evidence by default; explicitly request post-filing context for Current Developments or opt into automatic checks with `RISK_LIVE_CHECK=on`; the browser's “Compare risk changes” example preserves the selected companies and years.
- “What can this system do, and what does each agent do?” Capability answers use local descriptions without web research. Recognized pure capability questions need no model generation; semantic variants use the planner, then return the same local descriptions without a model coverage review.
- “How much of Qualcomm's FY2025 revenue came from automotive?”
- “Show Qualcomm FY2024 and FY2025 GAAP revenue, gross profit, operating income, and operating cash flow, then compare them.” Select QCOM and both years.
- “Which company had the largest earnings growth from FY2024 to FY2025?” Select all four companies and both years.
- “What explains AMD's FY2025 revenue growth, and did operating margin improve?” Select AMD and both years.

For direct worker runs and inspection:

```powershell
uv run --locked python scripts/research.py status
uv run --locked python scripts/research.py agent "What does AMD's amended FY2025 MD&A correct?" --company AMD --year 2025
uv run --locked python scripts/financials.py query --company AMD --year 2025 --period Q2 --basis ytd
uv run --locked python scripts/quant.py agent "Calculate AMD FY2024 versus FY2025 revenue growth and gross margin." --company AMD --year 2024 2025
uv run --locked python scripts/quant.py replay BUNDLE_ID
uv run --locked pytest -q
```

Use `--help` on each script for additional commands. [M4](docs/milestones/local-container/README.md) describes the local container profile. [Milestones](docs/milestones/README.md) own status; static filing RAGAS is measured; broader application and Cloud Run acceptance are separate.

## Generation providers

The default `GENERATION_PROFILE=codex` uses the host subscription. For direct providers, copy `.env.example` to ignored `.env` and supply `NVIDIA_API_KEY` and `NEBIUS_API_KEY`. Select **Hosted (NVIDIA + Nebius)** in the browser Models control, or set `GENERATION_PROFILE=api` as the server default. Each request keeps its selection; model names and reasons share the existing activity details. Both providers are required for normal hosted routing. API mode never uses CLI authentication.

The container defaults to `GENERATION_PROFILE=api`; the browser offers only profiles marked available by `GET /api/runtime`. Exact model IDs verified in M11 are NVIDIA `nvidia/nemotron-3.5-super-vl-120b-a12b` and Nebius `deepseek-ai/DeepSeek-V4-Flash-0731`. They are pinned in code, not configurable model-name environment variables. Local Codex requires an active subscription and authenticated CLI; hosted mode needs both provider keys. Tavily is a separate key for live research.

Existing local measurements estimate **$0.0021 per static Research question** (four hosted runs) and **$0.10–$0.13 for a full five-agent workflow** in M11. These historical `m11-v2` token estimates predate the added final source-grounding review in `m11-v3`; they exclude its overhead, unknown failed-attempt usage, Tavily, subscriptions and Google Cloud costs. They are not invoices or deployed-query measurements. [Evaluation](docs/evaluation.md#latency-providers-and-cost) owns measured costs and limits. Monitor **Nebius, NVIDIA, Tavily and Google Cloud usage/billing** during testing and operation; check account balances before large runs. [Provider dashboards](docs/milestones/provider-routing/README.md#provider-dashboards), [Tavily](https://app.tavily.com/), and [Google Cloud billing](https://console.cloud.google.com/billing) provide account visibility. No application code stops spending at a credit ceiling.

[M11](docs/milestones/provider-routing/README.md) owns model IDs, prices, dashboard links and account limits. No code blocks spend; limits are instructions in [AGENTS.md](AGENTS.md). NVIDIA failures and its 40 requests/minute pacing reroute calls to DeepSeek on Nebius.

```powershell
# Recorded calls and token-estimated cost per provider.
uv run --locked python scripts/providers.py
$env:GENERATION_PROFILE='api'
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8080
```

`/api/runtime` identifies the profile; activity details show each provider/model and routing reason.

```powershell
uv run --locked python scripts/evaluate_provider_routes.py --url http://127.0.0.1:8080 --output artifacts/providers/application.json
uv run --locked python scripts/evaluate_provider_routes.py --url http://127.0.0.1:8080 --dataset tests/fixtures/provider_full_workflows.json --output artifacts/providers/full-workflows.json
uv run --locked python scripts/compare_provider_models.py --output artifacts/providers/comparison.json
uv run --locked python scripts/start_local_container.py --profile api --port 8084
```

Capture makes real calls against seven development cases; it is not formal RAGAS scoring. Stop native generation before Docker acceptance so the test ledger has a single operating-system owner. The API container receives keys at runtime without a host bridge. Hosted generation runs on Cloud Run when its keys are present; M14 owns deployment verification and cross-instance coordination.

## Static filing RAGAS

`uv sync --locked` includes pinned evaluation dependencies. The judge uses the authenticated local Codex subscription and local ONNX embeddings. No hosted judge or embedding key is required. [Evaluation](docs/evaluation.md) reports all four metrics, per-question results, source review, latency, costs and limits. This direct Research evaluation disables web acquisition without changing application live defaults.

```powershell
uv run --locked python scripts/evaluate_ragas.py calibrate --output artifacts/ragas/calibration.json
uv run --locked python scripts/evaluate_ragas.py capture --dataset tests/fixtures/ragas_development.json --output artifacts/ragas/development.json
uv run --locked python scripts/evaluate_ragas.py score --dataset tests/fixtures/ragas_development.json --capture artifacts/ragas/development.json --output artifacts/ragas/development-scores.json
uv run --locked python scripts/evaluate_ragas.py capture --dataset tests/fixtures/ragas_heldout.json --output artifacts/ragas/heldout.json
uv run --locked python scripts/evaluate_ragas.py score --dataset tests/fixtures/ragas_heldout.json --reference-errata tests/fixtures/ragas_reference_errata.json --capture artifacts/ragas/heldout.json --output artifacts/ragas/heldout-scores.json
```

Capture uses the prepared corpus/index from setup; `--corpus` and `--index` select other paths. `--profile api` explicitly selects hosted generation. Controls in `tests/fixtures/ragas_controls.json` run through `capture` and stay outside metric denominators. `--resume` requires matching capture/runtime/data identities. Run scoring commands sequentially when sharing the judge cache. Repeated relevancy draws retain separate cached samples. A new model run can yield different scores.

The committed input artifacts can be rescored without regenerating answers or querying Chroma. The recorded report also supports arithmetic replay with zero model calls:

```powershell
uv run --locked python scripts/verify_ragas_report.py docs/milestones/experience-evaluation/evidence/RAGAS_2026-10-22.json --output artifacts/ragas/replayed-arithmetic.json
```

## Live sources

**MCP tool sharing (graded):** Current Developments, Filings Research and Risk Summary invoke the same Tavily Remote MCP `tavily_search` tool in different contexts. Risk Summary uses it for registered findings only with `RISK_LIVE_CHECK=on` (default off). Exercise the default sharing policy with a specific official-update check plus separate current developments: Research and Current Developments share search. A full five-agent request with an official-update clause and Risk opt-in can exercise all three callers. Each call appears as `node=live_mcp` with its agent, server and tool. Live calls need `TAVILY_API_KEY` and provider access. [Rationale](docs/architecture.md#mcp-tool-sharing); [M12 comparison](docs/milestones/risk-live-check/README.md).

Copy `.env.example` to ignored `.env` and supply `TAVILY_API_KEY` from your Tavily account. The key stays in the runtime environment. Live mode is the default when a key exists; set `LIVE_MODE=off` to disable acquisition or `LIVE_MODE=frozen` to replay recorded snapshots without new calls. `LIVE_CACHE` defaults to `artifacts/live/cache` and `LIVE_LEDGER` to `artifacts/live/usage.sqlite3`.

Current Developments uses Tavily Remote MCP search/extraction for recent events, requested calendar windows, developments since a filing, and outside reactions to selected releases. Research shares search for a specific official-update check, including mixed requests that also need developments. Explicit no-web instructions prevent acquisition. The planner identifies each requested output; coverage and final source-grounding reviewers check the composed answer before completion. Unsupported or unverifiable claims are removed and unresolved requested findings remain partial. [Architecture](docs/architecture.md#request-and-evidence) owns review bounds, date/source association and limitations; [M10](docs/milestones/current-developments/README.md) owns measured acceptance. Prices and valuation are unsupported.

```powershell
uv run --locked python scripts/demo_current.py --direct --output artifacts/current-direct.json
uv run --locked python scripts/demo_current.py --url http://127.0.0.1:8080 --output artifacts/current-app.json
uv run --locked python scripts/demo_current.py --browser --url http://127.0.0.1:8080 --output artifacts/current-browser.json
uv run --locked python scripts/start_local_container.py --live-mode live
uv run --locked python scripts/demo_current.py --url http://127.0.0.1:8084 --case nvda --refresh --output artifacts/current-container.json
```

Real demonstrations use account credits. Tests force frozen mode, isolated ledgers/caches and blocked default Tavily transport. Docker receives the key through an inherited runtime environment variable; the image contains no credentials. Native and container demonstrations share the per-host live ledger. [Evaluation](docs/evaluation.md) separates these checks from formal scores and deployed-provider measurements.

Capture the three development questions through the running application:

```powershell
uv run --locked python scripts/evaluate_usefulness.py --url http://127.0.0.1:8080 --output artifacts/usefulness-development.json
```

The capture command records actual answers/traces and the Tavily calls made since it started. `--dataset` accepts a JSON case list with `id`, `question`, `companies` and `years`; capture alone does not establish answer quality or a formal evaluation score.

For matched M12 comparisons, start separate server processes with `RISK_LIVE_CHECK=off` (Research baseline) and `RISK_LIVE_CHECK=on` (both uses, opt-in). Explicit no-web requests suppress acquisition in either process. Run captures serially when comparing wall times and per-host usage:

```powershell
uv run --locked python scripts/compare_risk_live.py --variant research=http://127.0.0.1:8093 --variant both=http://127.0.0.1:8092 --output artifacts/m12/comparison.json
```

Generation defaults to the local Codex subscription; Tavily still uses real account credits. `--profile api` selects hosted generation for targeted compatibility checks. `--dataset` accepts the same case format; `--resume` skips completed variant/case pairs after validating the dataset/profile.

## Self-contained local image

Complete the local source collection, financial collection and index ingestion above before building. Rebuilding the corpus uses `uv run --locked python scripts/research.py ingest`; the current 46-document inventory produces **11,764 chunks**. `uv run --locked python scripts/research.py status` checks the active index. A changed inventory requires a new verified count rather than assuming this count.

```powershell
docker build -t hw2-local .
uv run --locked python scripts/run_readiness_container.py --image hw2-local --name hw2-local --port 8087
docker stop hw2-local
```

The launcher passes the three keys from environment/ignored `.env` by name; it uses no mounts. The image includes the public runtime corpus and originals, financial snapshots, Chroma index, ONNX embedding model, prompts and all browser assets. The model downloads and validates during build, not on the first request. No host subscription login is included. `PORT` defaults to 8080 and the application runs as UID 10001. `scripts/start_local_container.py` remains a separate development harness for mounted data and the optional local Codex bridge.

## Cloud Run commands — draft for M14 verification

These commands are submission instructions only; M15 does not execute them. M14 must verify them in a fresh project, add the resulting public URL, test cold/warm behavior and resolve shared artifact storage before deployment acceptance. Generated Quant bundles/live snapshots currently use instance-local files; a multi-instance service needs shared storage for reliable inspection/downloads.

Requirements: Google Cloud CLI authenticated with `gcloud auth login`, a billing-enabled project, Docker/build access, and permission to enable APIs. The deploying principal needs Cloud Run Admin and Service Account User on the runtime service account; the build identity needs Artifact Registry write permission and its Cloud Build execution permissions. Secret Manager Admin (or narrower create/version permissions) provisions secrets; only the runtime service account needs Secret Accessor on the three named secrets. Replace the placeholder project/region/service values below. Store key files outside the repository.

```powershell
$env:GCP_PROJECT_ID='YOUR_PROJECT_ID'
$env:GCP_REGION='us-west1'
$env:CLOUD_RUN_SERVICE='company-research'
gcloud config set project $env:GCP_PROJECT_ID
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com iam.googleapis.com
gcloud artifacts repositories create hw2 --repository-format=docker --location=$env:GCP_REGION
gcloud iam service-accounts create hw2-runtime --display-name='HW2 runtime'
$runtimeIdentity="hw2-runtime@$env:GCP_PROJECT_ID.iam.gserviceaccount.com"
gcloud secrets create hw2-nebius --replication-policy=automatic --data-file=PATH_TO_PRIVATE_NEBIUS_KEY_FILE
gcloud secrets create hw2-nvidia --replication-policy=automatic --data-file=PATH_TO_PRIVATE_NVIDIA_KEY_FILE
gcloud secrets create hw2-tavily --replication-policy=automatic --data-file=PATH_TO_PRIVATE_TAVILY_KEY_FILE
foreach ($secretName in @('hw2-nebius','hw2-nvidia','hw2-tavily')) {
  gcloud secrets add-iam-policy-binding $secretName --member="serviceAccount:$runtimeIdentity" --role=roles/secretmanager.secretAccessor
}
$imageUri="${env:GCP_REGION}-docker.pkg.dev/${env:GCP_PROJECT_ID}/hw2/company-research:v1"
gcloud builds submit --ignore-file=.gcloudignore --tag $imageUri .
gcloud run deploy $env:CLOUD_RUN_SERVICE --image=$imageUri --region=$env:GCP_REGION --platform=managed --allow-unauthenticated --service-account=$runtimeIdentity --set-env-vars=GENERATION_PROFILE=api,RISK_LIVE_CHECK=off --set-secrets=NEBIUS_API_KEY=hw2-nebius:latest,NVIDIA_API_KEY=hw2-nvidia:latest,TAVILY_API_KEY=hw2-tavily:latest --memory=2Gi --cpu=2 --concurrency=2 --timeout=900 --min-instances=0 --max-instances=1
```

The single-instance setting is an initial validation configuration, not proof of artifact persistence or aggregate NVIDIA pacing. M14 owns the resource/retention decision and public-service tests. Configure Cloud Billing budgets/alerts and monitor all four providers; alerts are operational controls, not application spend stops.

`.gcloudignore` explicitly includes the prepared runtime data despite Git ignoring it. Inspect the local upload list with `gcloud meta list-files-for-upload .` before a remote build; it reads `.gcloudignore` and must include the manifest, raw originals, prepared text and `chroma_index/active.json`, and exclude credentials. `.dockerignore` applies again inside the submitted build context.

## Submission export

Commit the intended source first. This exporter reads **HEAD**, not uncommitted working files, and adds the prepared public runtime data so the exported directory can build the same image without mounts. For a smaller source-only archive use `--source-only` and run the setup/index commands before Docker build.

```powershell
uv export --frozen --no-dev --no-hashes --no-emit-project --output-file requirements.txt
uv run --locked python scripts/export_submission.py --output artifacts/submission.zip
Expand-Archive -LiteralPath artifacts/submission.zip -DestinationPath artifacts/submission-clean
```

The export excludes `.env`, `.codex-tmp/`, `artifacts/`, `AI_TRANSCRIPT.md`, Python caches and `__pycache__/`; it includes pinned `requirements.txt`, placeholder `.env.example` and a separate archive manifest. It includes the committed `PROCESS_LOG.md` unchanged. **Rylan Wade must write its 200–300 words total across four sections and commit it before the final submission export.** A template log and a missing public URL remain submission gaps.
