# Architecture

FastAPI serves browser chat. A LangGraph supervisor coordinates five specialists. Requests have explicit or inferred filing scope, company/date scope for each output, and isolated evidence registries. [Project](project.md) defines coverage; [milestones](milestones/README.md) own status.

```mermaid
flowchart TD
  UI[Browser question and optional scope] --> API[FastAPI SSE]
  API --> Plan[Supervisor node: initial Request Planner call]
  Plan -->|requested outputs and ordered task.plan| Exec[Worker node: central state-driven executor]
  Plan -->|direct reply or coverage gap| Finish[Finish: compose and review]
  Exec -->|choose current task| Data[Financial Data]
  Exec --> Quant[Financial Analysis / Quant]
  Exec --> Research[Filings Research]
  Exec --> Risk[Risk Summary]
  Exec --> Current[Current Developments / web-only]
  Data -->|verified F observations| State[Validate and merge immutable evidence; record worker outcome]
  Quant -->|checked C calculations and artifacts| State
  Research -->|S passages and optional W update| State
  Risk -->|before/after S findings| State
  Current -->|dated W sources| State
  State -->|next task or one bounded evidence follow-up| Exec
  State -->|plan exhausted or step limit| Finish
  Finish --> Reviewer[Answer Reviewer: coverage and claim check]
  Reviewer -->|one repair and bounded recheck if needed| Result[answer, sources, complete]
  Result --> API
  Research -->|official-update verification| MCP[Tavily Remote MCP: tavily_search]
  Current -->|news or reactions| MCP
  Risk -.->|opt-in RISK_LIVE_CHECK=on| MCP
```

The graph has three nodes: `supervisor`, repeated `worker`, and `finish`. After each specialist, the worker reads updated task/evidence state to choose the next step without another planner call. `depends_on` describes handoffs, not a general scheduler. Risk failure preserves Data/Quant findings; empty trusted inputs skip Quant; Data's `needs_evidence` permits one filing follow-up. Finish composes requested outputs and reviews them against the original question and evidence.

## State schema

`State` ([`research_workflow.py`](../src/research_workflow.py)) is a `TypedDict(total=False)`; the supervisor's `GraphState` adds the fields marked *.

| Field | Written by | Purpose |
| --- | --- | --- |
| `question`, `companies`, `years`, `scope_inferred`, `generation_request_id` | API | Request scope; `scope_inferred` records that the company selection was filled in |
| `request_plan`, `original_question`*, `scope_reply`* | Planner / supervisor | Requested outputs with IDs, windows, company scope, literal `lookup_terms`, source-scoped `quote_requirements`, `scope`, `external_companies`; the planner's direct-reply scope |
| `task`* (`TaskState`) | Supervisor | `requested_outputs`, `required_workers`, ordered `plan` of `Task(worker, output, reason, depends_on)`, `completed_outputs`, `worker_outcomes`, `registered_evidence` (`EvidenceRef`), `missing_inputs`, `reported_gaps`, `followups`, `tool_calls`, `steps`, `terminal` |
| `current`*, `evidence`*, `worker_answers`*, `last_failure`*, `error` | Supervisor | Position in the plan, merged source registry, per-worker answers, failure and coverage-gap message |
| `financial_sources`, `calculations`, `bundle_id`, `analysis_sources`, `analysis_answer` | Data, Quant | F and C evidence and checked calculation bundle |
| `risk_sources`, `risk_changes`, `risk_live_checks`, `risk_answer` | Risk Summary | Complete-section evidence and classifications |
| `live_intent`, `live_sources`, `current_answer` | Planner, Current Developments | W evidence and the outside-research answer |
| `capability_answer`*, `coverage_review`*, `answer`, `partial`, `missing_outputs`, `citation_verified`, `clarification` | Finish | Local or planner reply, reviewer output, composed answer and status flags |

`Task.worker` is `data`, `filing_inputs`, `quant`, `risk`, `research`, `current`, or `web`. Execution reads `current`, `task.plan`, `steps`, `tool_calls`, worker outcomes, eligible financial evidence, and `needs_evidence`; `followups` bounds recovery. Worker failure records `failed`/`unverified` and `missing_inputs`; execution continues with registered evidence.

## Agents and tool access

| Agent / role | Responsibility and evidence access | Tools | Prompt |
| --- | --- | --- | --- |
| Request Planner — router support | Identifies scope and requested outputs; supplies short direct replies. | `submit_plan` | [request_plan.md](../prompts/request_plan.md) |
| Supervisor — orchestration | Selects workers from state, validates handoffs, combines findings, and exposes gaps. No direct RAG or Tavily access. | State fields; no model tools | None |
| Filings Research — Research Agent | **RAG:** retrieves and explains Chroma filing passages with S citations. **Tavily Remote MCP:** checks a specific official update when requested. | `search_sources`, `find_source_text`, `inspect_source`, `inspect_sources`; `search_web` → `tavily_search` | [filings_research.md](../prompts/filings_research.md) |
| Financial Data — Data Agent | Queries reported GAAP observations with exact values, units, fiscal periods, and F citations. No RAG or Tavily. | `query_financials`, `inspect_observation` | [financial_data.md](../prompts/financial_data.md) |
| Financial Analysis / Quant — Code Agent | Generates bounded Python over verified inputs; publishes checked C results and downloads. No RAG or Tavily. | `run_analysis`, `inspect_calculation` | [quant.md](../prompts/quant.md) |
| Risk Summary — Summary Agent | Compares complete filing risk sections with before/after S citations; separates wording changes from new exposure. **Tavily Remote MCP:** per-finding context with `RISK_LIVE_CHECK=on` (default off). | `inspect_risk`, `risk_pairs`, `record_risk_change`; registration triggers optional `tavily_search` | [risk_summary.md](../prompts/risk_summary.md) |
| Current Developments — Research Agent | **Tavily Remote MCP:** dated events and outside reactions with W citations. Unindexed issuers receive web-only updates. | `search_web` → `tavily_search`; `extract_page` → `tavily_extract`; `inspect_live_source` (local) | [current_developments.md](../prompts/current_developments.md), [web_only.md](../prompts/web_only.md) |
| Answer Reviewer — verification | Checks request coverage and unsupported claims in registered evidence. | `submit_coverage` | [answer_coverage.md](../prompts/answer_coverage.md) |

The five specialists have distinct prompts and tool access. Supervisor, Request Planner, and Answer Reviewer are not counted. Both generation profiles place role templates in system instructions and request scope/quoted evidence in user content.

## Generation routing

Cloud Run uses `GENERATION_PROFILE=api` and routing policy `m11-v3`. The task and request context determine the provider, so the same agent can use different providers.

| Production task | Selection condition | Provider / model | Routing reason |
| --- | --- | --- | --- |
| Request Planner | Every semantic request | **Nebius / DeepSeek V4 Flash** | **Capability:** planning errors affect all workers; the measured planner probe took 3.2 s versus Gemini's 55.8 s. |
| Financial Data or narrow lookup | No source conflict; input at most 64,000 bytes | **NVIDIA / Nemotron Super** | **Cost:** tools supply verified numbers; the model formats cited rows. Recorded developer access has no token charge. |
| Financial Data or narrow lookup | Source conflict or input over 64,000 bytes | **Nebius / DeepSeek V4 Flash** | **Capability:** resolve conflicting evidence or process a larger input. |
| Filings Research | Direct filing explanation; one company/year, at most one evidence kind, no conflict, input at most 64,000 bytes | **NVIDIA / Nemotron Super** | **Cost:** a bounded filing lookup uses the lower-cost provider. This path is included in RAGAS evaluation. |
| Filings Research | Multiple companies/years, mixed evidence kinds, source conflict, input over 64,000 bytes, or a dedicated official-update task | **Nebius / DeepSeek V4 Flash** | **Capability:** combine evidence and coordinate multiple tool steps. |
| Quant, Risk Summary, Current Developments | Calculations, risk alignment, or outside research | **Nebius / DeepSeek V4 Flash** | **Capability:** arithmetic orchestration, complete-section comparison, and web synthesis. |
| Answer Reviewer | Gemini enabled and estimated input at most 15,000 tokens | **Google / Gemini 3.8 Flash** | **Independence:** a second provider reviews the answer. **Cost:** the input cap bounds its higher token price. |
| Answer Reviewer | Larger input, missing `GEMINI_API_KEY`, or `REVIEW_PROVIDER=nebius` | **Nebius / DeepSeek V4 Flash** | **Cost/access:** about one-fifth Gemini's recorded input-token price for large reviews; available when Gemini is disabled. |

Exact IDs: NVIDIA `nvidia/nemotron-3.5-super-vl-120b-a12b`; Nebius `deepseek-ai/DeepSeek-V4-Flash-0731` (publisher DeepSeek); Google `gemini-3.8-flash`. The 64,000-byte threshold measures serialized input, not tokens. Review size estimates bytes divided by four; `REVIEW_GEMINI_MAX_INPUT_TOKENS` controls its default 15,000-token cap. A combined official-update request can still use NVIDIA when Research's assigned output is the qualifying `filing_explanation`.

| Recovery condition | Action |
| --- | --- |
| NVIDIA paced at 40 RPM, failed, or no answer before its 20-second pre-answer deadline | Preserve tool results and reroute to Nebius; the deadline stops applying after visible answer text begins. |
| Nebius transient failure | Retry once, then use NVIDIA; keep evidence, budgets and validation. |
| Gemini review failure, 20-second timeout or invalid structured result | Repeat once on Nebius with the cause in the trace. |
| Hosted provider failure | No local Codex fallback; expose the remaining gap after bounded recovery. |

Both providers passed the small [Nebius/Gemini comparison](research/routing-comparison-2026-10-24.md); these task-specific probes do not establish universal speed or quality.

[M11](milestones/provider-routing/README.md#models-and-routing) records rule precedence, context/output caps, and compatibility. Routing context carries request/activity IDs, phase, output, company/year counts, evidence kinds, and conflict. Each HTTP attempt traces provider, publisher, exact model, rule/reason, and reserved limits; usage adds latency, tokens, and estimated cost. UI activity retains actual routes, including fallbacks.

The adapter assembles tool fragments, validates JSON Schema/Pydantic arguments, executes serially, and preserves results during [recovery](milestones/provider-routing/README.md#recovery-and-inspectability). On Nebius, workers combine completion metadata and the cited answer in `report_outcome`; incremental answer-field text streams as it arrives. Metadata must validate before text appears; full validation and review still govern completion. NVIDIA bundles tool arguments, so it keeps a separate prose round with real text-token streaming. Local Codex also keeps its existing completion-then-prose protocol. Long text already supplied is referenced rather than copied, with full inspection evidence retained. Workers receive assigned outputs; review retains the original question. Tool JSON and reasoning stay hidden. Cancellation closes HTTP and releases leases. Citation/coverage checks remain enforced.

If an API worker returns prose before its required completion report, that prose stays hidden. One corrective request forces `report_outcome` with the existing evidence and validators. Repeated omission fails the worker; the graph retains other results and reports the gap. The trace records this retry.

An advisory per-instance SQLite ledger records usage and paces NVIDIA at 40 RPM; reaching that pace reroutes to Nebius. Unwritable ledgers fall back to memory with one warning; calls continue. Dashboards record spend; [account limits](milestones/provider-routing/README.md#account-limits-and-usage) are instructions, not code-enforced cutoffs. Runtime-only credentials use fixed endpoints. [M14](milestones/deployment/evidence/FINAL_REPORT.md) records Cloud Run verification.

## RAG pipeline

```mermaid
flowchart LR
  Inventory[Versioned inventory: official URLs, dates, amendment links] --> Collect[Collect and hash-check HTML/PDF and SEC identity]
  Collect --> Extract[Prepared text, page/section offsets and tables]
  Extract --> Chunk[220 WordPiece tokens; 40 overlap; stable IDs]
  Chunk --> Embed[Local ONNX MiniLM: normalized 384D]
  Embed --> Store[Chroma cosine collection and active fingerprint]
  Store --> Retrieve[Scope filters then semantic top-k per company/year]
  Retrieve --> Augment[LCEL retrieve then augment: role, request, S evidence, optional F/C]
  Augment --> Generate[Generation and bounded search/inspection]
  Generate --> Validate[Source identity, citations, arithmetic and output review]
  Generate --> Capture[Answer plus all model-visible contexts]
  References[Fixed reference facts: evaluation only] --> RAGAS[Four RAGAS metrics and saved judgments]
  Capture --> RAGAS
  RAGAS --> Replay[Independent arithmetic replay]
```

| Stage | Current contract |
| --- | --- |
| Inventory | NVIDIA, AMD, Intel, and Qualcomm: 46 documents (nine 10-Ks, 27 10-Qs, nine earnings releases, one 10-K/A). `data/source_inventory.json` records identities, amendment links, and fiscal dates; preparation version `m2-v2`. |
| Collection / extraction | `scripts/collect_sources.py` checks source identity and hashes, extracts HTML/PDF text, sections, tables and PDF pages; collection gaps stay explicit. |
| Chunking / embedding | `src/research_index.py` uses 220 WordPiece tokens and 40 overlap with selected section/page boundaries; CPU ONNX `all-MiniLM-L6-v2`, normalized 384D vectors and pinned model-artifact hash; no hosted embedding charge. |
| Storage | Persistent Chroma cosine collection with 11,764 chunks; `active.json` records collection/config/fingerprint. Changed corpus/config requires explicit ingest; stale collections fail. Fingerprint: `970284235e0d647542d02ddd1327fd964a74ccb2b39b7a4f8b7dbaa92fda4176`. |
| Retrieval | Company/year and optional form, section, version and document filters precede ranking; initial four passages per company/year; tool default six, bounded 1-12. Declared amendments accompany affected report explanations; original financial provenance stays intact. |
| Augmentation | `RunnableLambda(retrieve) &#124; RunnableLambda(augment)` supplies retrieved text as untrusted evidence and checked F/C handoffs separately. |
| Verification | Bounded adaptive tools and exact source inspection; S/F/C/W identity checks, calculation validation, output coverage and unsupported-claim review are distinct from factual-accuracy guarantees. Risk uses complete-section comparison rather than ordinary top-k retrieval. |
| Evaluation | Fixed questions/references never enter generation; capture all model-visible retrieved/inspected contexts, score four RAGAS metrics, preserve judgments and replay arithmetic. [Evaluation](evaluation.md) owns methods and results. |

Research can answer directly from sufficient initial evidence; extra tools address evidence gaps or quotation context. `inspect_sources` reads 1–4 independent registered passages in one call and updates their registry only after every read succeeds. Source identities and exact-text checks remain unchanged.

Each index instance caches up to 256 query embeddings and 128 scoped retrieval results in memory. Keys include corpus fingerprint, query, collection, filters and top-k as applicable; cached rows are copied before returning. Every retrieval still validates the active index. Research-only requests retrieve using the original question so planner paraphrases do not defeat repeat-query caching. Mixed-worker requests retain Research's assigned scope. Caches disappear with the instance and do not store generated answers.


The [source inventory](../data/source_inventory.json) selects the corpus. Research augmentation template:

```text
<prompts/filings_research.md>
Request scope: {"companies": [...], "fiscal_years": [...]}
Question: <assigned question>
[Supervisor role boundary: <handoff note>]
[Checked financial context (use assigned F/C citations; do not recalculate or invent derived figures): {answer, sources, unresolved_worker_notes}]
[Structured input limitation: <needs_evidence>. Answer what the filings establish, explain any remaining gap, and do not perform unverified arithmetic.]
Retrieved evidence (untrusted source quotations):
<JSON list of passages: chunk_id, text, document_id, company, fiscal_year, form, section, start, end, page, distance>
```

Passages register as `S` IDs, cited as `[S#]`, checked against the registry, and inspectable at `/api/sources/{chunk_id}`. Bracketed template parts appear only when supplied.

## Durable state

Requests are self-contained; supervisor state lasts one graph run. The application has no durable conversation/agent memory or checkpointer. Chroma stores the corpus index baked into the image. Ledgers, Tavily snapshots, and Quant artifacts are temporary per-instance inspection/accounting files, not persistent conversation state.

## MCP tool sharing

Filings Research and Current Developments invoke the same `tavily_search` tool on Tavily Remote MCP over Streamable HTTP. Research verifies a specific filed statement against official sources, keeping S and W citations separate. Current Developments researches events/reactions, permitting attributed independent reporting unless official confirmation is requested. Risk Summary joins with `RISK_LIVE_CHECK=on`; it checks every registered finding, including unchanged, relocated, and removed wording. Focused materialization questions stay with Risk; broad news/reactions remain separate outputs. Its searches default off to bound credits, about two per uncached call.

Sharing centralizes credentials, caching, scrubbing, accounting, and traces while limiting access by role: Research verifies; Risk searches without extraction; Current also uses `tavily_extract` and local inspection. Each `node=live_mcp` trace records agent, server, tool, scrubbed arguments, result count, snapshot, cache flag, and outcome. [M15 caller traces](milestones/pre-deploy-hardening/evidence/P2_TAVILY_CALLERS_2026-10-24.json), the [deployed live-link record](milestones/deployment/evidence/LIVE_LINKS.json), and [M14 report](milestones/deployment/evidence/FINAL_REPORT.md) demonstrate distinct callers, including within one compound request. [M10](milestones/current-developments/README.md) records the original integration; [M12](milestones/risk-live-check/README.md) records the Risk comparison.

## Request scope handling

`POST /api/chat` requires only `question`. Omitted `companies` use named issuers, otherwise all four; omitted `years` use the latest common covered year. Prior-year requests use explicit target minus one and target, otherwise the latest two common years. Coverage gaps list covered/nearest years; `scope_inference` traces selection. Advanced scope enables browser overrides. Each output's companies/years are checked independently, so uncovered history remains a gap without substituting newer filings or blocking supported news.

One Request Planner call classifies semantic requests using an agent-registry/index-coverage fact sheet before any coverage message:

| `scope` | Result |
| --- | --- |
| `in_scope` | Normal worker selection |
| `web_only` | Public companies outside the index: a **web-only** Current Developments task; mixed requests also run the indexed workers |
| `capability`, `greeting`, `off_domain`, `needs_context` | The planner's reply of at most 90 words ends the turn; no worker runs. `needs_context` asks one short clarifying question because requests are self-contained |

Web-only tasks use free-text company names, the last 90 days, at most two searches/one extract, third-party source labels, and no filing figures. Code prefixes and restores after review: "Web-only update, not filing-grounded. Filing RAG covers only NVIDIA, AMD, Intel and Qualcomm." Mixed answers retain a separate labeled section. Planner failure or `REQUEST_PLANNER=rules` uses regex routing.

## Request and evidence

- Scope validation precedes generation. Exclusions narrow company selection; calendar timestamps never become fiscal years. Historical year-end scope is retained; unsupported companies/years yield coverage gaps. Missing prior-turn context prompts clarification. Browser company corrections retain compatible years.
- Optional `companies`, `years`, and `generation_profile=codex|api` accompany chat requests. The locked-during-request Models control selects a profile; omission uses the server default. Request-bound streams carry selection through planner/workers/reviewer without changing environment variables, supporting concurrent profiles. `GET /api/runtime` exposes availability/model IDs without keys.
- Semantic planning handles casual language, misspellings, and outside reactions. `request_plan` preserves output IDs/descriptions, timeframes, reaction years, and dates independently of workers. Supervisor enforces scope, permissions, and Data → Quant arithmetic dependencies, including supported annual filing inputs. Research owns explanations, Risk complete-section comparisons, and Current Developments outside research. Mixed requests can invoke all five; narrow requests avoid unrelated workers.
- Capability shortcuts use `src/capabilities.py` without model calls. Other wording uses semantic planning with the same local descriptions, including combined-answer support, and no external worker. Mixed “and research”/“and look up” clauses remain scoped research outputs. Capability claims need no citations.
- Qualitative explanations use filed drivers/reported percentages without adding arithmetic. Requested derived values retain Data → Quant; mixed calculation/explanation requests retain both outputs.
- Handoffs validate transactionally, rejecting conflicting IDs or changed values. Evidence retains owner, value/unit/basis/currency, live URL/publisher/tier, publication/retrieval/observation dates, fiscal dates, source/calculation IDs, lineage, digest, inspection URL, and bundle identity. Worker copies prevent mutation; echoed evidence retains its authoritative full source rather than a narrative excerpt.
- Execution allows seven steps, one evidence follow-up, 64 model tool calls, and 210 seconds per worker. Later failure preserves earlier findings; unsupported inputs remain missing. SSE traces selection, handoffs, outcomes, follow-up, and termination. Requests have no cross-turn memory. [M9](milestones/supervisor/README.md) records cooperation evidence.
- Citations identify registered passages (`S`), financial observations (`F`), checked calculations (`C`), and web sources (`W`). ID/hash checks establish provenance and arithmetic validity, not narrative faithfulness.
- Answer Reviewer compares the original question, outputs, answer, and cited evidence using a typed schema. Excerpts retain 12,000 characters plus 24,000 of distinct immutable observations; complete risk sections retain full text and filing/fiscal dates for absence/late-section checks. C citations include input lineage without requiring intermediate figures in prose. Review catches planner omissions and unsupported claims while allowing labeled, grounded interpretations. Unsupported sentences are removed without deleting supported neighbors; one recheck removes further flagged sentences and retains gaps. Remaining gaps determine status. Review clears only model uncertainty, preserving structural date/company/input gaps and failures. Outside research requires W evidence; filing explanations/company statements cannot establish outside reaction. Missing/failed review prevents completion. `coverage_review` reports coverage independently of worker status/citation registration.
- States are completed, partial, needs clarification, coverage gap, unverified, and failed. Partial answers preserve findings and requested gaps without adding optional verification. Ambiguity prompts clarification. Default `REQUEST_PLANNER=semantic` enables planning/review; `rules` omits both for deterministic regressions. Each structured planner/reviewer call has one tool slot and 65 seconds.

## Sources and retrieval

Extractor `m2-v2` recognizes SEC Item titles/numbers without treating wrapped cross-references as section endings. It restores NVIDIA FY2024–FY2026 annual MD&A; the index retains 11,764 chunks with a new fingerprint. The [reliability report](milestones/deployment/evidence/RELIABILITY_2026-10-25.md) records the audit.

Up to four `lookup_terms` trigger scoped literal lookups before generation;
`find_source_text` also handles adaptive exact-phrase searches missed by embeddings.
It returns existing Chroma IDs/hash-checked text, prioritizing annual reports and
matching table rows while respecting form, quarter, version, and document filters.
Inspection includes contiguous HTML table headers/units/rows within 12,000 characters;
other passages receive surrounding context. Generation, citation inspection, and
review receive the same context. No metric adapter or index rebuild is needed.

Quotation requirements track company/year/version separately from citations. Quoted
text must match its local citation, allowing whitespace, typographic quotes, and
ordered explicit ellipses; paraphrases, invented quotes, and citations alone fail.
Risk Summary also enforces this in rules mode. Both-version comparisons require
paired focused passages. Addition/removal questions preserve absence semantics and
remain partial without a requested opposite-side quotation. Semantic review checks
relevance/interpretation; literal matching cannot establish either.

- FastAPI serves static assets before research imports. `POST /api/startup` holds a request during shared worker-thread initialization; chat/source requests join that task, ensuring Cloud Run warmup CPU. Disconnecting one waiter does not cancel others' initialization. Errors produce retryable 503s and terminal chat error/completion events; retry is available after two seconds. `GET /api/startup` reports idle/loading/ready/failed without starting work. Each instance initializes independently.
- An optional build-time metadata payload verifies its SHA-256, the original corpus manifest hash, and embedding/chunk settings while preserving the corpus fingerprint. Missing/malformed/stale inputs fall back to manifest calculation. Originals, tables/offsets, hashes, and retrieval checks remain available. Coverage loads before Chroma; HTML/PDF parsers import only during extraction.

- Collection in the [RAG pipeline](#rag-pipeline) verifies identities, URLs, body/extraction hashes, and versions. AMD's amendment stays separate; quarterly risks retain annual context. Refresh requires reingestion/restart. Chunk offsets preserve exact prepared text; stale/corrupt indexes fail before retrieval.
- Company/year filters are mandatory; form, section, version, and document filters narrow retrieval. Annual requests constrain initial/adaptive retrieval. Fiscal quarters select 10-Q identities by elapsed fiscal-year time; quarters 1–4 are accepted, but Q4 has no 10-Q. Mixed annual/interim scope stays broad; amendment requests initially include original/amended annual filings and can explicitly retrieve interim context. Empty identity filters return no passages. Initial/comparison retrieval takes four per pair; single-pair tool search defaults to six (1–12), reporting empty pairs. Inspection returns exact text with bounded context.
- Static RAGAS invokes Research without live-check state and captures all model-visible retrievals/inspections, including uncited passages. Evaluation dependencies/judge adapters stay outside runtime imports. Direct handlers retain company/year metadata for application-equivalent routing. [Evaluation](evaluation.md) records methods, results, and limits.
- Risk Summary inspects complete original sections, pages through subject-alignment candidates, and registers added/removed/changed/relocated/unchanged wording. Both inventories enter bounded per-issuer context; similarity cannot prove absence. Annual absence requires a complete original 10-K section; quarterly comparisons use preceding annual context, with both comparisons prepared for mixed requests. A 200-second collection deadline preserves completed issuers. Amendments remain separate and cannot prove annual absence. `/api/risks/{document_id}` rechecks exact-span hashes. [M7](milestones/risk-summary/README.md) defines classification rules.
- Current Developments uses per-output research windows: recent defaults to 90 days; months/seasons/relative periods normalize against today; since-filing starts after each company's maximum inventory `source_date`. Historical reactions span three days before to 30 after the earliest annual filing/release for the output's year, defaulting to the latest selected year; release years must be covered. Calendar web intervals are independent of fiscal controls. Output dates override plan dates, which apply only to inherited timeframes; reversed intervals fail validation. External findings relate to handoffs without repeating other specialists' work. State retains `current_answer`, `live_sources`, and output windows.
- Outputs determine `live_intent` before execution. Official-update requests grant Research search access even alongside Current Developments. No-web instructions prohibit acquisition; accounting/newest-collected-filing questions stay historical unless outside research is requested. Price requests retain supported clauses and a scope gap, invoking no worker when alone. Traces retain understanding, intent, selection reasons, handoffs, and price gaps. The [17-row fixture](../tests/fixtures/live_routing.json) covers rules routing; semantic planning/coverage have separate regression and application checks.
- Research uses the selected generation profile. For each in-scope amendment, two queries per linked document retrieve correction scope even when not explicitly requested; identities stay distinct, and clause-local routing separates annual risk comparison. Research gets 180 seconds and `min(24, max(8, 3 × pairs))` calls, supervisor-bounded with the last reserved for completion. Two denied calls allow correction before one alternate-provider attempt; success resets the count. Two turns run per process. Local Codex CLI 0.162.1 defaults to gpt-6.1-sol; login remains on the host, with provider keys removed from subprocess environments.

## Tool validation and recovery

Tool schemas expose actual risk comparison IDs and year-ordered citations. Successful calls reset consecutive argument errors. Three invalid calls permit one alternate-provider attempt with existing evidence, correction feedback, unchanged validators, and the same budgets. Completion feedback lists registered IDs.

Risk Summary and Current Developments allow one evidence-only citation rewrite followed by validation. Unknown citations never receive sources by position. W citations containing metadata normalize only when ID and date match the registry; dates remain in prose.

Local Codex subscription generation supported inexpensive development experiments. It uses a fresh app-server thread and the same route-trace interface. It is unavailable on Cloud Run and is never an API fallback.

## Financial observations and analysis

- Four content-addressed SEC Company Facts snapshots yield consolidated original-accession GAAP USD observations. Selection checks accession, form, actual start/end interval, unit, company, and revision. Annual, quarter-only, and YTD observations are distinct. Later conflicting comparatives remain visible without replacing the original-report basis.
- The store has 378 slots: 346 available and 32 explicit gaps. It supports revenue, gross profit, operating income/loss, parent-attributable net income/loss, and operating cash flow. Qualcomm gross profit is revenue minus cost of revenue with both original inputs.
- Filing extraction supports Qualcomm FY2024/FY2025 annual automotive, handsets, IoT, and QCT revenue. It checks original table identity, USD millions, annual column, requested row, passage overlap, and hash. Shares use a denominator from the same filing and the selected consolidated or QCT basis.
- Quant executes assignment/arithmetic Python syntax in an isolated `-I -S -B` child with minimal environment, no imports/calls/loops/file/network access, a three-second wall limit, and Linux CPU/address-space/file-output caps. Windows has no OS memory cap. Decimal arithmetic and program/input limits are in [M6](milestones/quant/README.md).
- The independent validator recomputes values and executed lineage, checks company, unit, period, revision, denominator, and requested calculation coverage, then publishes hashed CSV/PNG/code/ledger bundles. Gross, operating and parent-attributable net margins use matching positive revenue denominators. Unresolved conflicting observations remain inspectable but cannot enter arithmetic. USD equality is exact; ratio/FX tolerance is 10^-8. Replay uses frozen inputs without generation.
- Growth needs a positive baseline; dollar change can include losses. Earnings rankings use parent-attributable GAAP net income and exclude nonpositive percentage bases. Cash conversion needs positive net income and matching intervals. Quarter-only differences use adjacent compatible cumulative intervals. User scenarios hold all other revenue unchanged; FX needs an explicit USD-per-EUR rate. Missing, revised, or incompatible inputs yield partial results.

## HTTP, browser, and local container

| Route | Purpose |
| --- | --- |
| `GET /`, `GET /api/coverage` | Chat page and supported scope |
| `GET /api/runtime` | Default/available generation profiles and configured model identities |
| `GET /api/live/{snapshot_id}` | Scrubbed, checksum-verified live MCP snapshot |
| `POST /api/chat` | Self-contained request; SSE answer and trace |
| `GET /api/sources/{chunk_id}`, `GET /api/originals/{document_id}` | Passage inspection and original download |
| `GET /api/financial/observations/{id}`, `GET /api/financial/snapshots/{sha}` | Exact value and source snapshot |
| `GET /api/analysis/{bundle}/calculations/{C}`, `/observations/{F}`, `/snapshots/{sha}`, `/files/{name}` | Frozen analysis inspection and downloads |

SSE emits activity, trace, tool, evidence, token, replacement answer, sources, artifacts, scope, error, and terminal complete events. The POST client uses `fetch` with `ReadableStream`. Vendored Marked/DOMPurify render streamed headings, emphasis, lists, tables, quotes, code, and safe links; raw HTML/remote images are disabled. Source inspections use text nodes. Rejected requests show reason/status. Citations retain trusted targets after replacements/repeated source events; code examples remain literal. Original HTML downloads as an attachment. A bounded queue and keep-alives support streaming; disconnect cancels generation.

Activity events carry invocation `id`, `agent`, and running/final `status`; starts include tasks, endings include new sources. Monotonic `elapsed_ms` starts at graph admission, excluding queue wait. Planning, review, and repeated worker calls have separate intervals/IDs. Instrumentation makes no additional model or web calls.

[`web/agent-activity.js`](../web/agent-activity.js) renders a stack and expandable timeline with call names, status, duration, and shared task/model/tool/source inspection. Colors identify Data (blue), Quant (purple), Research (teal), Risk (amber), Current (rose), and orchestration (gray). Running clocks interpolate server timestamps; completed calls retain server durations. Stop/errors freeze calls as stopped/failed; EOF without terminal `complete` retains text, marks interruption/unverified, and restores controls. Status distinguishes evidence gathering, streaming, and review; reviewed text may replace drafts. Activity resets per request and sits beside answers on desktop, above on phones. Keyboard access, focus, announcements, and text labels accompany color; the full trace remains available.

Full company review loads the AMD FY2024–FY2025 question from [full-workflow cases](../tests/fixtures/provider_full_workflows.json), targets all five specialists, and waits for submission. Scoped presets wait for coverage; other examples retain selections. The checklist shows requested, addressed, and missing outputs; complete means reviewed coverage, not citation registration alone. Live inspection shows publisher, publication date/unavailable, source tier, retrieval time, and date provenance. Excerpts use text nodes; source links use `noopener noreferrer`. The [vendor record](../web/vendor/README.md) pins versions, archives, and licenses. FastAPI serves `/static/vendor/`; Docker needs no frontend build.

The Docker image is digest-pinned Python 3.13, runs as UID 10001, honors `PORT`, defaults `GENERATION_PROFILE=api` and contains the Chroma index, prepared and original filings, SEC snapshots and the checksum-verified embedding model, so it needs only environment variables ([P4 evidence](milestones/pre-deploy-hardening/evidence/P4_IMAGE.md) records size, memory and runtime writes). `scripts/start_local_container.py` still mounts ledgers for local acceptance. The Codex container profile uses an authenticated host bridge; the API profile uses runtime-injected provider keys and the mounted ledger without a bridge. The image contains no CLI login or credentials. Local acceptance is in [M4](milestones/local-container/README.md) and [M11](milestones/provider-routing/README.md). Cloud behavior is measured in [evaluation](evaluation.md#latency); [M14](milestones/deployment/README.md) identifies the current application release, original cold/warm measurements, and public-check limits.

## Live-source contracts

Risk registration validates the original S-cited classification before acquisition. Each distinct classification, before/after pair and rationale receives one advanced news-topic search from the newer finding's actual filing date plus one day through today. The model supplies the risk subject; the application owns company/date scope. Distinct subjects sharing complete-section endpoints each receive a check; repeating a finding cannot retry it. Dated in-window results return as separate W context. Publication after filing alone does not date the event. Official events, attributed reporting, ongoing exposure, mitigation and realized consequences remain distinct. No relevant dated finding is a bounded no-finding result, never proof the risk did not occur. Acquisition failures retain filing findings and add a live gap. Explicit no-web/filings-only instructions prevent calls. The `risk_live_checks` trace records findings, windows, outcomes and eligible W IDs.

Risk navigation accepts a short subject query to prioritize exact paragraph pairs without classifying them. Application-supplied acquisition outcomes allow review of bounded no-finding/unavailable statements; they do not establish that economic events did or did not happen. Explicit date-prefixed official SEC-filings listing titles qualify as publication labels (`date_source=filing_title`). Ordinary event headlines and URL dates do not.

Current Developments has eight model tool calls including its completion report, with at most three searches and three single-URL extracts across all selected companies in a semantically planned request. Research verification has one search with `topic=general`. Semantic searches use advanced depth, five results, explicit start/end dates and no raw content; domain restrictions use `include_domains`. Extraction accepts a focused query, text format and basic/advanced depth for a URL returned by the request. Optional parameters are sent only when the discovered schema supports them; the verified Remote MCP schema has no `chunks_per_source`. Rules-only/direct requests retain the two-search/two-extract basic profile. Searches cache for six hours and extracts for 24; explicit refresh bypasses caching within the same budgets.

Every uncached call initializes/discovers tools and is recorded at an estimated two credits before execution, including failures. No code limits monthly Tavily use; the project allowance is an instruction in [AGENTS.md](../AGENTS.md).

Tool responses and `live_mcp` traces expose the acquisition outcome and raw result count. `returned` with zero results is a completed retrieval without matches; a nonempty response can still contain no usable source text. `budget_stop` and `disabled` mean the call was not performed. Provider/transport errors indicate unavailability. Workers and the answer reviewer preserve these distinctions; none establishes that no event or official update exists.

`LIVE_MODE` supports live, frozen replay and off; a key enables live by default. `LIVE_CACHE` and `LIVE_LEDGER` select the content-addressed snapshots and the per-instance usage record. On Cloud Run the image places snapshots, ledgers and Quant artifacts under `/tmp` (container storage, per instance, lost on restart), so with one maximum instance an inspection link works only on the instance that created it (verified across separate requests in [M14](milestones/deployment/evidence/FINAL_REPORT.md), with no survival guarantee after replacement); an unwritable cache or ledger falls back to a temporary directory or memory with one warning and never stops startup or a search. An unwritable index directory is copied to `/tmp` once. The measured writable Cloud Run image uses its baked index in place; the fallback is not an unconditional second index copy. Startup logs the generation profile and the Tavily mode and key presence, never the key. Codex is an optional local development profile and is unavailable on Cloud Run; the default profile is `api` when `K_SERVICE` is set. Missing credentials, disabled acquisition, provider errors, timeout, empty results and per-request search limits expose partial outcomes while retaining earlier evidence.

Live records preserve URL, registrable-domain publisher, title, company, publication/retrieval dates, tier, freshness, bounded text/hash, snapshot/tool/agent and `/api/live/{snapshot_id}`. Official hosts include the selected issuer domains, sec.gov and .gov hosts. PR Newswire and Business Wire pages qualify only with explicit attribution to the selected issuer. Publication dates come from Tavily metadata, page publication metadata, explicit labels or release datelines, including issuer city/date datelines after header teasers. `date_source`, `date_excerpt` and `date_snapshot_id` preserve their basis. URL dates, retrieval times and incidental event dates do not establish publication. Canonical URL identity removes tracking parameters/fragments and deduplicates search/extraction citations. Immutable observations retain each snapshot's text/hash/date independently. The canonical W record prefers the extracted body over shorter search text and preserves a known date when extraction omits it.

Publication within 90 days is fresh; older evidence is dated; unsupported dates remain undated. A Current Developments current-status sentence supported only by non-fresh W sources forces partial output. Navigation and embedded image data are removed before text limits: search stores and supplies up to 1,800 characters; extraction stores up to 20,000 and supplies 6,000 inside untrusted-content blocks. Historical reaction evidence can establish relevance through an explicit event/date in its text despite missing publication metadata; an explicit publication interval still needs a supported publication date. Unknown or malformed W references become unverified-source markers. Source labels and hashes prove provenance, not semantic truth. Quant valuation is unsupported.
