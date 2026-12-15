# Company Research Assistant

A multi-agent research application that answers company questions with cited filings, reported financial data, checked calculations, and dated web research.

A LangGraph supervisor coordinates five specialists and streams their activity alongside the answer. Readers can open the filing passage behind a claim, inspect a reported financial observation, or download a calculation with its frozen inputs and results.

![Recorded evaluation capture showing a cited filing answer, specialist activity, and its source passage](docs/milestones/deployment/evidence/CHROME_PUBLIC.png)

*Evaluation capture of the research interface; source passages and routing decisions remain inspectable.*

## Research workflows

| Question | How the application handles it |
| --- | --- |
| What does AMD's annual-filing amendment correct? | Retrieves the amendment separately from the original filing and cites the corrected passage. |
| How much did NVIDIA's annual revenue grow? | Retrieves reported observations, checks units and periods, and runs a calculation with downloadable evidence. |
| What changed between two years of Intel risk disclosures? | Compares complete risk sections and preserves before-and-after quotations. |
| What happened after a company filed its report? | Adds dated web evidence while keeping it distinct from filing evidence. |

The indexed corpus contains **46 verified documents and 11,764 chunks** covering NVIDIA, AMD, Intel, and Qualcomm. It includes FY2024–FY2025 for all four and FY2026 for NVIDIA. Other public companies receive labeled web-only research. Fiscal years are company-specific; the [coverage record](docs/project.md) gives exact dates.

## Architecture

```mermaid
flowchart TD
    Browser[Browser question] --> API[FastAPI and SSE]
    API --> Plan[Request planner and supervisor]
    Plan --> Filings[Filings Research]
    Plan --> Data[Financial Data]
    Plan --> Quant[Financial Analysis / Quant]
    Plan --> Risk[Risk Summary]
    Plan --> Current[Current Developments]
    Filings <--> Index[Chroma filing index]
    Risk <--> Sections[Complete risk sections]
    Data <--> SEC[SEC financial snapshots]
    Data --> Quant
    Filings <--> MCP[Tavily Remote MCP]
    Current <--> MCP
    Filings --> Review[Answer composition and review]
    Data --> Review
    Quant --> Review
    Risk --> Review
    Current --> Review
    Review --> Browser
```

**Stack:** Python 3.13, LangGraph, FastAPI, Server-Sent Events, vanilla JavaScript, Chroma, local ONNX embeddings, Tavily Remote MCP, Docker, Google Cloud Run.

- **Distinct specialists:** each has its own prompt and tools. The supervisor selects work from the question and updates execution from the returned evidence.
- **Traceable calculations:** Quant runs bounded Python arithmetic over verified inputs and publishes inputs, code, results, CSVs, and charts.
- **Inspectable routing:** generation uses NVIDIA, Nebius, and optional Gemini review. The interface shows the selected provider and reason.
- **Answer review:** requested outputs and cited claims are checked before completion. Unsupported claims are removed; missing evidence leaves an explicit partial answer.
- **Shared live research:** specialists use the same Tavily MCP integration while retaining role-specific access and source identities.

## Evaluation

| Recorded check | Result | Scope |
| --- | --- | --- |
| RAGAS faithfulness | 1.0000 mean | Four fixed filing questions, web disabled |
| RAGAS answer relevance | 0.7945 mean | Same four questions |
| RAGAS context precision / recall | 0.7907 / 1.0000 | Same four questions |
| Warm AMD amendment request | 11.472 s median total | Three measured repeats on the evaluated API deployment |
| Warm Qualcomm revenue request | 8.491 s median total | Three measured repeats on the evaluated API deployment |

The four-question RAGAS suite measures Filings Research, not every specialist or live research. Same-family generation and judging, small samples, and recorded partial answers limit the conclusions. The [evaluation report](docs/evaluation.md) includes judgments, arithmetic replay, costs, provider comparisons, and failures. Measurements identify their model versions; they are not current provider performance claims.

## Run locally

Requires Python 3.13, [uv](https://docs.astral.sh/uv/), and network access for the initial source and embedding-model downloads. Commands below use PowerShell.

```powershell
git clone https://github.com/waderylan/company-research-assistant.git
cd company-research-assistant
uv sync --locked
Copy-Item .env.example .env
```

Set `GENERATION_PROFILE=api`, `NEBIUS_API_KEY`, `NVIDIA_API_KEY`, and `TAVILY_API_KEY` in the ignored `.env`. `GEMINI_API_KEY` is optional for small-input answer review; otherwise Nebius reviews.

```powershell
uv run --locked python scripts/collect_sources.py collect
uv run --locked python scripts/research.py ingest
uv run --locked python scripts/financials.py collect
uv run --locked uvicorn main:app --host 127.0.0.1 --port 8080
```

Open `http://127.0.0.1:8080`. Source collection creates the corpus; ingest creates the local Chroma index using ONNX MiniLM embeddings. A recorded index build took 18.17 minutes with model and package downloads cached; fresh download time was not measured. See the [reproduction record](docs/milestones/deployment/evidence/GRADING_READINESS.md#archive-reproduction).

The local default profile is `codex`, which requires a separately installed and authenticated Codex CLI. Use the explicit API profile above for provider-key setup. Exact model IDs and configuration are in [.env.example](.env.example) and [src/provider_models.py](src/provider_models.py).

## Verification and limits

```powershell
uv run --locked pytest -q tests
uv run --locked python scripts/collect_sources.py verify
```

The tests block provider HTTP and Tavily calls. Source verification checks originals and hashes; downloaded sources are needed for that check.

Questions are self-contained: the application does not retain conversation memory. Trading, live prices, valuation, and personal portfolio advice are outside scope. Calculation downloads and inspection state are instance-local. The repository includes deployment instructions and recorded evidence; this README does not advertise a live service.

## Documentation

- [Architecture, tools, retrieval, and provider routing](docs/architecture.md)
- [Corpus coverage and fiscal periods](docs/project.md)
- [Evaluation and recorded costs](docs/evaluation.md)
- [Documentation map](docs/README.md)
- [Full deployment recipe and original course README](COURSEWORK.md)
- [Assignment requirements](docs/reference/assignment/Assignment_2_Description.md)

Built by Rylan Wade for USC CSCI 599.
