# Public-Company Research Assistant

Rylan Wade's CSCI 599 Assignment 2 project. The local application answers cited filing questions, checks consolidated GAAP figures and calculations, and researches dated current developments for NVIDIA, AMD, Intel, and Qualcomm. All four cover FY2024–FY2025; NVIDIA also covers FY2026. [Documentation map](docs/README.md) links the current scope, architecture, milestones, evidence, and assignment.

**Coverage and scope.** Filing RAG, financial data, calculations and risk comparison cover only NVIDIA, AMD, Intel and Qualcomm. A public company outside them gets a web-only update through the shared Tavily MCP, labeled in its first sentence as not filing-grounded. Greetings, off-domain requests and requests with missing context get a short planner reply. Each request is self-contained; nothing is remembered between requests. `POST /api/chat` needs only `question`; companies and fiscal years are inferred when omitted:

```powershell
curl.exe -N -X POST http://127.0.0.1:8080/api/chat -H "Content-Type: application/json" -d '{"question": "Summarize the main business risks in Qualcomm latest annual filing."}'
```

## Run locally

Requirements: Python 3.13, [uv](https://docs.astral.sh/uv/), network access for initial source/model downloads, and either an authenticated Codex CLI (`codex login`) or the API provider setup below.

```powershell
uv sync --locked
uv run --locked python scripts/collect_sources.py collect
uv run --locked python scripts/research.py ingest
uv run --locked python scripts/financials.py collect
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080`, select companies and fiscal years, and ask a self-contained question. Fiscal years select historical filings and numbers; current web research uses the timeframe in the question. The page streams answers, a requested-output checklist, inspectable citations, and checked analysis artifacts. Activity shows each agent call in color with its status and duration. Expand Timeline or select a call to inspect its task, model, tools, and sources. [Architecture](docs/architecture.md#http-browser-and-local-container) defines the activity contract. Local data and generated outputs are ignored by Git. `uv run --locked python scripts/collect_sources.py verify` checks downloaded originals.

Try:

- “What has happened at the selected companies since their latest filings? Cite dated sources.”
- “What has happened with Qualcomm lately?” Select QCOM; ordinary recent questions use the last 90 days.
- “Explain Qualcomm's revenue change from the filings, then research how outside commentators reacted.” Select QCOM and FY2024–FY2025; the answer separates filing drivers from reactions around the selected annual release.
- “Compare reactions to Qualcomm's FY2024 and FY2025 results, then tell me what's new lately.” Select both years; each research output retains its own timeframe.
- “Is the export-control risk in the latest annual filing still current? Check for an official update.” This example preserves the selected companies.
- “Compare Qualcomm's customer-concentration risk between FY2024 and FY2025.” Select QCOM and both years. Risk Summary compares complete risk sections; with `RISK_LIVE_CHECK=on` it also checks every registered finding for dated post-filing context. The browser's “Compare risk changes” example preserves the selected companies and years.
- “What can this system do, and what does each agent do?” Capability answers use local descriptions without web research. Recognized pure capability questions need no model generation; semantic variants use the request planner/reviewer with the same descriptions.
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

Use `--help` on each script for additional commands. [M4](docs/milestones/local-container/README.md) describes the local container profile. [Milestones](docs/milestones/README.md) own status; RAGAS results are in [evaluation](docs/evaluation.md); Cloud Run deployment and its cold/warm measurements remain pending (M14).

## Generation providers

The default `GENERATION_PROFILE=codex` uses the host subscription. For direct providers, copy `.env.example` to ignored `.env` and supply `NVIDIA_API_KEY` and `NEBIUS_API_KEY`. Select **Hosted (NVIDIA + Nebius)** in the browser Models control, or set `GENERATION_PROFILE=api` as the server default. Each request keeps its selection; the provider, model and routing reason appear on each agent card, in a one-line routing summary under the answer, and in the trace. Hosted routing needs `NEBIUS_API_KEY`, `NVIDIA_API_KEY` and `TAVILY_API_KEY`. `GEMINI_API_KEY` is optional: Gemini 3.8 Flash reviews answers whose review input is at most `REVIEW_GEMINI_MAX_INPUT_TOKENS` (default 15,000 tokens), because cost grows with input size and Nebius is cheaper for larger reviews; without the key, or with `REVIEW_PROVIDER=nebius`, Nebius reviews and the trace says why. Gemini never plans, runs workers or serves long contexts. API mode never uses CLI authentication.

[M11](docs/milestones/provider-routing/README.md) owns model IDs, prices, dashboard links and account limits. No code blocks spend; limits are instructions in [AGENTS.md](AGENTS.md). NVIDIA failures and its 40 requests/minute pacing reroute calls to DeepSeek on Nebius; a Gemini review that fails or exceeds 20 seconds repeats on Nebius. The [routing table](docs/architecture.md#generation-routing) lists each row's dimension.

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

**MCP tool sharing (graded):** Filings Research (official-update check) and Current Developments (news, reactions and web-only updates) invoke the same Tavily Remote MCP `tavily_search` tool in different contexts; Risk Summary joins them when `RISK_LIVE_CHECK=on` (default off, to bound Tavily credits). Exercise sharing with an official-update question (“Is the export-control risk in NVIDIA's latest annual filing still current? Check for an official update.”) and a news question (“What has NVIDIA announced recently?”), or one request with both clauses. Each call appears as `node=live_mcp` with its agent, server and tool. Live calls need `TAVILY_API_KEY` and provider access. [Rationale](docs/architecture.md#mcp-tool-sharing); [M12 comparison](docs/milestones/risk-live-check/README.md).

Copy `.env.example` to ignored `.env` and supply `TAVILY_API_KEY` from your Tavily account. The key stays in the runtime environment. Live mode is the default when a key exists; set `LIVE_MODE=off` to disable acquisition or `LIVE_MODE=frozen` to replay recorded snapshots without new calls. `LIVE_CACHE` defaults to `artifacts/live/cache` and `LIVE_LEDGER` to `artifacts/live/usage.sqlite3`.

Current Developments uses Tavily Remote MCP search/extraction for recent events, requested calendar windows, developments since a filing, and outside reactions to selected releases. Research shares search for a specific official-update check, including mixed requests that also need developments. Explicit no-web instructions prevent acquisition. The planner identifies each requested output, and a separate reviewer checks the original question, answer and cited excerpts before completion. Unsupported claim spans are removed and the repaired answer receives one bounded recheck; unresolved requested findings remain partial. [Architecture](docs/architecture.md) owns tool limits, dates and caching; [M10](docs/milestones/current-developments/README.md) owns measured acceptance. Prices and valuation are unsupported.

```powershell
uv run --locked python scripts/demo_current.py --direct --output artifacts/current-direct.json
uv run --locked python scripts/demo_current.py --url http://127.0.0.1:8080 --output artifacts/current-app.json
uv run --locked python scripts/demo_current.py --browser --url http://127.0.0.1:8080 --output artifacts/current-browser.json
uv run --locked python scripts/start_local_container.py --live-mode live
uv run --locked python scripts/demo_current.py --url http://127.0.0.1:8084 --case nvda --refresh --output artifacts/current-container.json
```

Real demonstrations use account credits. Tests force frozen mode, isolated ledgers/caches and blocked default Tavily transport. Docker receives the key through an inherited runtime environment variable; the image contains no credentials. Native and container demonstrations share the per-instance live ledger. [Evaluation](docs/evaluation.md) separates these checks from formal scores and deployed-provider measurements.

Capture the three development questions through the running application:

```powershell
uv run --locked python scripts/evaluate_usefulness.py --url http://127.0.0.1:8080 --output artifacts/usefulness-development.json
```

The capture command records actual answers/traces and the Tavily calls made since it started. `--dataset` accepts a JSON case list with `id`, `question`, `companies` and `years`; capture alone does not establish answer quality or a formal evaluation score.

For matched M12 comparisons, start separate server processes with `RISK_LIVE_CHECK=off` (Research baseline) and `RISK_LIVE_CHECK=on` (both uses). Explicit no-web requests suppress acquisition in either process. Run captures serially when comparing wall times and per-instance usage:

```powershell
uv run --locked python scripts/compare_risk_live.py --variant research=http://127.0.0.1:8093 --variant both=http://127.0.0.1:8092 --output artifacts/m12/comparison.json
```

Generation defaults to the local Codex subscription; Tavily still uses real account credits. `--profile api` selects hosted generation for targeted compatibility checks. `--dataset` accepts the same case format; `--resume` skips completed variant/case pairs after validating the dataset/profile.

## Request log

Each chat turn prints two JSON lines to stdout (`chat_request`, then `chat_response` with the answer capped at 6,000 characters); Cloud Run stores them in Cloud Logging. Set `REQUEST_LOG=off` to disable it. Trace events carry provider, model, routing rule and estimated cost per call.

## Container image and Cloud Run (draft; M14 verifies)

The [2026-10-24 M14 attempt](docs/milestones/deployment/evidence/FINAL_REPORT.md) verifies the clean image and two local requests, confirms linked billing, enables the required APIs, and creates the `hw2` Artifact Registry repository and runtime service account in `csci-599-hw2`. Budget-alert setup stops after two CLI failures. No service is deployed; the commands below remain an unverified draft. The approved target is `us-west1` / `csci599-a2`, with maximum one instance, all four secrets, and Gemini reviews capped at 15,000 input tokens. Do not run the older generic project, registry or scaling values below unchanged.

The image holds everything the app reads at run time (index, filings, SEC snapshots, embedding model, all `web/` assets) and needs only environment variables; it defaults to `GENERATION_PROFILE=api`. Generated data is not in git, so run the setup commands in [Run locally](#run-locally) (`collect_sources.py collect`, `research.py ingest`, `financials.py collect`) before building. [P4 evidence](docs/milestones/pre-deploy-hardening/evidence/P4_IMAGE.md) records the 1.76 GB size, about 440 MB resident memory after a RAG query and a 214 MB writable index copy; use 2 GiB of memory.

```bash
docker build -t hw2 .
docker run --rm -p 8080:8080 --env-file .env -e REVIEW_PROVIDER=nebius hw2   # local check; .env stays outside the image

# Draft Cloud Run deployment: do not run before M14 verifies it.
export GCP_PROJECT_ID=your-project-id GCP_REGION=us-west1     # as in .env.example
gcloud config set project ${GCP_PROJECT_ID}
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com
# Export the four key values in your shell first. GEMINI_API_KEY is optional: drop it from this loop and from --set-secrets to run with Nebius reviews only.
for k in NEBIUS_API_KEY NVIDIA_API_KEY GEMINI_API_KEY TAVILY_API_KEY; do printf "%s" "${!k}" | gcloud secrets create $k --data-file=-; done
# Let the Cloud Run runtime service account read the secrets (default account: PROJECT_NUMBER-compute@developer.gserviceaccount.com).
gcloud projects add-iam-policy-binding ${GCP_PROJECT_ID} --member="serviceAccount:$(gcloud projects describe ${GCP_PROJECT_ID} --format='value(projectNumber)')-compute@developer.gserviceaccount.com" --role=roles/secretmanager.secretAccessor
gcloud builds submit --tag gcr.io/${GCP_PROJECT_ID}/multi-agent-rag          # .gcloudignore keeps the generated data and drops secrets
gcloud run deploy multi-agent-rag --image gcr.io/${GCP_PROJECT_ID}/multi-agent-rag --platform managed --region ${GCP_REGION} \
  --allow-unauthenticated --memory 2Gi --cpu 1 --concurrency 4 --timeout 300 --min-instances 0 --max-instances 3 \
  --set-env-vars GENERATION_PROFILE=api,RISK_LIVE_CHECK=off \
  --set-secrets NEBIUS_API_KEY=NEBIUS_API_KEY:latest,NVIDIA_API_KEY=NVIDIA_API_KEY:latest,GEMINI_API_KEY=GEMINI_API_KEY:latest,TAVILY_API_KEY=TAVILY_API_KEY:latest
```

Cold start, concurrency, cross-instance behavior and public-URL checks are M14's. Usage records, Tavily snapshots and Quant artifacts live under `/tmp` on each instance, are advisory and not durable, and are not shared; with one maximum instance an artifact link works only on the instance that created it (M14 verifies). Codex is an optional local development profile and does not appear on Cloud Run.

## Cost and access

Estimated token-based provider cost per request, from the [final probe run](docs/milestones/pre-deploy-hardening/evidence/SUMMARY.md) (single runs, not invoices): greeting, off-domain and clarification replies about $0.0005; a direct filing question $0.009–0.018; a multi-agent financial analysis $0.004–0.020; a news or web-only update $0.008–0.016 plus about 4–8 Tavily credits (two per uncached call); a four-section risk comparison $0.013–0.064. A Gemini answer review costs $0.003–0.007 at 3,000–8,000 input tokens (about $0.011 at the 15,000-token cap); Gemini is $0.75/M input and $3.75/M output through 2026-12-31 and $1.50/$7.50 from 2027-01-01. Nebius is $0.14/M and $0.28/M; NVIDIA developer access is free at 40 requests per minute. A request that fans out over many tool rounds on a large input is the main cost risk.

Monitor spend in the [Nebius dashboard](https://tokenfactory.nebius.com/), [Google AI Studio usage](https://aistudio.google.com/usage), Google Cloud billing and the Tavily dashboard; set a Google Cloud budget alert and a Cloud Run `--max-instances` cap before sharing the URL. The usage record (`scripts/providers.py`, `artifacts/live/usage.sqlite3`) is per instance, advisory and not durable; the dashboards are the record of spend. [M11](docs/milestones/provider-routing/README.md#account-limits-and-usage) lists account limits.

## Submission archive

`uv run --locked python scripts/export_submission.py` writes `artifacts/submission.zip` and a manifest from tracked files only (`git archive HEAD`): source, `docs/`, `README.md`, `PROCESS_LOG.md`, `requirements.txt` and `.env.example`. It excludes `.env*` files, credentials, `artifacts/`, caches, `AI_TRANSCRIPT.md` and the generated `chroma_index/`, `data/corpus/` and `data/financials/`, which the commands in [Run locally](#run-locally) rebuild. `--with-runtime-data` adds that data for local verification only.
