# Architecture

The application is a FastAPI browser chat backed by a LangGraph supervisor and five specialists. Each request has an explicit or inferred filing scope, output-specific company/date scope, and an isolated evidence registry. [Project](project.md) defines coverage; [milestones](milestones/README.md) own status.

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

The compiled graph has three nodes: initial `supervisor`, repeated `worker`, and `finish`. The worker node invokes a specialist and reads the updated task/evidence state before choosing the next step; it does not call the planner again on each hop. `depends_on` describes handoffs, not a general dependency scheduler. A failed Risk task preserves Data/Quant findings; empty trusted financial inputs skip Quant; Data's `needs_evidence` can insert one filing follow-up. Limits and immutable source checks still apply. Finish composes independently requested outputs, then checks the original question against the evidence.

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

`Task.worker` is one of `data`, `filing_inputs`, `quant`, `risk`, `research`, `current`, `web`. The executor reads `current`, `task.plan`, `steps`, `tool_calls`, worker outcomes, eligible financial evidence and `needs_evidence`; `followups` bounds recovery. A failed worker records `failed` or `unverified`, adds `missing_inputs`, and the graph continues with the evidence already registered.

## Agents and tool access

| Agent name | Role | Description |
| --- | --- | --- |
| Supervisor | Orchestration | Plans requested outputs, coordinates specialists from task state, validates handoffs, and combines supported findings while exposing gaps. |
| Filings Research | Research | Retrieves and explains official filing passages with citations and checks a specific official update when requested. |
| Financial Data | Structured data | Retrieves reported financial observations with exact values, units, fiscal periods, and source identity. |
| Financial Analysis / Quant | Code and calculations | Generates bounded Python calculations over verified inputs and publishes independently checked results and downloadable artifacts. |
| Risk Summary | Document summary | Compares complete risk disclosures, preserves before/after citations, and distinguishes changed wording from new exposure. |
| Current Developments | Live research | Uses dated web search and extraction to explain recent developments or outside reactions with separate web citations. |

Request Planner and Answer Reviewer are supporting stages, outside the five-specialist count. Known role templates enter system instructions; request scope and quoted source evidence enter user content in both generation profiles.

Tool schemas expose actual risk comparison IDs and year-ordered citation choices. A successful tool call clears the consecutive argument-error count. Three consecutive invalid argument calls permit one alternate-provider attempt with the existing evidence, correction feedback, and unchanged validators; tool and worker budgets still bound the invocation. Completion feedback lists registered citation IDs. Risk Summary and Current Developments can make one evidence-only rewrite for missing or invalid citations, then run the same validation again. No unknown citation is assigned a source by position. A W citation containing publication metadata normalizes only when its ID and date match the registry; dates remain visible in prose.

The NVIDIA route has a 20-second deadline for tool rounds and time to the first visible answer token before its Nebius fallback. That deadline stops applying once visible answer prose starts, so a slow stream is not restarted. Gemini review retains its separate 20-second deadline.

Extractor `m2-v2` recognizes closing SEC Item titles as well as numbers. A wrapped cross-reference cannot terminate an MD&A or risk section. NVIDIA FY2024–FY2026 annual MD&A sections are restored; the rebuilt index retains 11,764 chunks with a new fingerprint. The [reliability report](milestones/deployment/evidence/RELIABILITY_2026-10-25.md) owns the source audit and measured follow-up.

Specialization is distinct tools and a distinct prompt per agent; none is a relabeled copy of another.

| Agent | Syllabus menu | Responsibility | Distinct tools | Prompt |
| --- | --- | --- | --- | --- |
| Request Planner | Router support (not counted) | Scope, requested outputs and short direct replies | `submit_plan` | [request_plan.md](../prompts/request_plan.md) |
| Supervisor | Router / Supervisor (not counted) | Worker selection, order, handoffs, termination | none (state fields) | none |
| Filings Research | Research Agent (RAG and citations) | Filing explanations with S citations | `search_sources`, `find_source_text`, `inspect_source`, `search_web` (official-update check only) | [filings_research.md](../prompts/filings_research.md) |
| Financial Data | Data Agent (structured queries) | Reported GAAP values with F citations | `query_financials`, `inspect_observation` | [financial_data.md](../prompts/financial_data.md) |
| Financial Analysis / Quant | Code Agent (code generation and analysis) | Checked arithmetic with C citations | `run_analysis`, `inspect_calculation` | [quant.md](../prompts/quant.md) |
| Risk Summary | Summary Agent (summaries with citations) | Complete-section risk comparison | `inspect_risk`, `risk_pairs`, `record_risk_change` | [risk_summary.md](../prompts/risk_summary.md) |
| Current Developments | Research Agent (web) | Dated outside events and reactions with W citations; web-only mode for unindexed issuers | `search_web`, `extract_page`, `inspect_live_source` | [current_developments.md](../prompts/current_developments.md), [web_only.md](../prompts/web_only.md) |
| Answer Reviewer | Verification | Coverage and unsupported-claim check | `submit_coverage` | [answer_coverage.md](../prompts/answer_coverage.md) |

## Request scope handling

`POST /api/chat` needs only `question`. When `companies` is omitted the question's named issuers are used, or all four; omitted `years` default to the latest year every selected company covers; when the plan requires a prior year, an explicit target uses target minus one and target; otherwise the two latest common years are used. A coverage-gap reply lists each company's covered years and the nearest covered year. The `scope_inference` trace records both. The browser sends overrides only when enabled in Advanced scope. Output-specific companies and historical years are checked independently, including mixed outside-company news requests. Uncovered historical outputs remain gaps without substituting newer filings or blocking supported news.

The Request Planner classifies every semantic request (one call, with a fact sheet built from the agent registry and index coverage) before any coverage message:

| `scope` | Result |
| --- | --- |
| `in_scope` | Normal worker selection |
| `web_only` | Public companies outside the index: a **web-only** Current Developments task; mixed requests also run the indexed workers |
| `capability`, `greeting`, `off_domain`, `needs_context` | The planner's reply of at most 90 words ends the turn; no worker runs. `needs_context` asks one short clarifying question because requests are self-contained |

The web-only task searches the last 90 days with free-text company names, at most two searches and one extract, treats every source as third-party and never uses filing figures. The code, not the model, begins the answer with "Web-only update, not filing-grounded. Filing RAG covers only NVIDIA, AMD, Intel and Qualcomm." and restores it after review; mixed answers carry it in a separate section. Planner failure or `REQUEST_PLANNER=rules` falls back to the regex path.

## Request and evidence

- Scope validates selected companies and fiscal years before generation. Explicit exclusions narrow company scope before worker selection; calendar timestamps do not become fiscal years. Historical year-end requests retain their intended scope. Unsupported companies/years return a coverage gap. Requests requiring unavailable prior-turn assumptions ask for clarification. The browser offers a clickable company correction that retains compatible years.
- `POST /api/chat` accepts optional `companies`, `years` and `generation_profile=codex|api`. The browser Models control submits the selection; the server default applies only when omitted. A request-bound stream carries the selection through planner, workers and reviewer without mutating environment variables. Concurrent requests can select different profiles. The control is locked during a request. `GET /api/runtime` supplies profile availability and model identities without keys.
- A bounded semantic planner identifies each requested output before worker selection, including casual language, misspellings and outside-reaction requests. `request_plan` preserves output IDs/descriptions, per-output timeframe, reaction year and explicit dates independently of the worker plan. The supervisor enforces company scope, tool permissions and dependency order: Data → Quant for arithmetic, the annual filing-input handoff for supported components, Research for filing explanations, Risk Summary for complete-section comparisons, and Current Developments for outside research. A mixed request can invoke all five specialists; narrow requests avoid unrelated workers.
- Recognized capability questions use local role descriptions in `src/capabilities.py` without model or provider calls. Semantic planning also recognizes capability wording outside these shortcuts and answers from the same complete local description, including combined-answer support, without an external-research worker. Mixed casual clauses such as “and research” or “and look up” remain research outputs with normal scope checks. Capability claims do not require source citations.
- Qualitative explanations use filed business drivers, including management's reported percentages, without creating an arithmetic requirement. Explicitly requested growth rates, ratios and other derived values retain the Data → Quant dependency; mixed calculation/explanation requests retain both outputs.
- `TaskState` carries requested/complete outputs, required workers, ordered `Task` reasons/dependencies, worker outcomes, registered `EvidenceRef` records, missing inputs, counts and terminal status. Evidence preserves owner, exact value/unit/basis, currency, live URL/publisher/tier/publication date, observation time, fiscal dates, source/calculation IDs, lineage, provenance digest, inspection URL and bundle identity. Every handoff validates transactionally; conflicting IDs or changed figures are rejected. Worker copies prevent mutation of earlier evidence; echoed handoffs retain the authoritative full source rather than replacing it with a bounded narrative excerpt.
- Workers return to the supervisor after each task. Limits are seven steps, one supported evidence follow-up, 64 executed model tool calls, and a 210-second worker deadline. A later failure preserves earlier verified findings; unsupported inputs stay missing. SSE traces expose selection, handoff evidence, actual outcome, follow-up and termination. Requests remain self-contained with no cross-turn memory. [M9](milestones/supervisor/README.md) owns cooperation evidence and limits.
- `S` citations are registered passage IDs, `F` citations are financial observations, `C` citations are verified calculations, and `W` citations are live web sources. IDs and source hashes are checked. This proves provenance and arithmetic validity, not every narrative claim's semantic faithfulness.
- A separate bounded Answer Reviewer compares the original question, requested outputs, composed answer and cited source excerpts. Preferred excerpts retain 12,000 characters plus up to 24,000 characters of distinct immutable observations. Complete risk-section citations instead retain their entire registered text and filing/fiscal dates so late-section claims and absence checks remain reviewable. Checked calculations include their registered financial-input lineage even when the answer cites only C results; intermediate inputs need not be printed unless requested. Typed models generate and validate the review schema. The reviewer checks clauses omitted by the plan and unsupported factual claims, while allowing clearly labeled interpretation grounded in cited facts. Unsupported sentences are removed at sentence boundaries, preserving supported neighboring sentences; one bounded second review checks the repaired answer. Further flagged sentences are removed and their gaps retained. Final remaining gaps determine status. Successful review can clear only worker-reported model uncertainty, preserving structural date/company/input gaps and failures. Outside research needs W evidence. A filing explanation cannot satisfy public reaction, and company statements cannot establish outside opinion. Missing or failed review prevents a complete result. `coverage_review` exposes addressed outputs and gaps independently of worker completion and citation registration.
- Completion states are completed, partial, needs clarification, coverage gap, unverified, and failed. Partial answers retain useful findings and identify unsupported requested outputs, without adding optional verification requirements. Ambiguous requests ask for clarification. `REQUEST_PLANNER=semantic` is the default; `rules` keeps deterministic routing for frozen regressions and omits model planning/review. Planner and reviewer calls have one structured tool slot and a 65-second deadline each.

## Sources and retrieval

Requested filed facts can carry up to four short literal labels in `lookup_terms`.
Research performs a scoped lookup for each label before generation; its
`find_source_text` tool also supports adaptive lookups when semantic retrieval misses
an exact phrase. This complements the embedding search. It returns existing Chroma
chunk IDs and hash-checked source text, prioritizing annual reports and matching
table row labels within the permitted scope. Explicit form, quarter, version and
document filters still apply. Table inspection includes contiguous HTML table
headers, units and rows when the table fits a 12,000-character bound; other passages
retain ordinary surrounding context. The same context reaches generation, citation
inspection and answer review. No new metric adapter or index rebuild is required.

Explicit quotations carry company/year/version requirements independently of
citations. Coverage checks require quoted answer text to match its locally cited
source, allowing whitespace, typographic quotes and ordered explicit ellipses.
An invented quotation, paraphrase or citation alone cannot satisfy this check.
Risk Summary also checks its own output, including rules-mode execution. General
comparisons requiring both versions restrict registration to paired, focused
passages; explicit addition/removal questions preserve their absence semantics and
remain partial if a requested opposite-side quotation cannot be supplied. Semantic
review still owns relevance and interpretation; literal matching alone does not
prove either.

- FastAPI serves the page and static assets before loading research dependencies. During initial browser rendering, `POST /api/startup` holds a request open while one shared task initializes the engine in a worker thread; direct chat/source requests join the same task. Request-based Cloud Run billing therefore supplies CPU during warmup. A disconnected waiter does not cancel initialization for other requests. Startup errors remain visible, return a retryable 503 from warmup, and produce terminal error/completion events for chat. The next request can retry after two seconds. `GET /api/startup` reports idle/loading/ready/failed without starting work. Each new instance repeats this process; no durable conversation state is added.
- The image build creates an optional canonical metadata payload. Loading verifies its SHA-256 and the complete original corpus manifest's SHA-256, checks current embedding/chunk settings, and preserves the existing corpus fingerprint. Missing, malformed or stale cache inputs fall back to the original manifest calculation. Original files, extraction tables/offsets, source hashes and retrieval validation remain available. Coverage metadata works before Chroma initializes. HTML/PDF parser imports occur only during extraction.

- `data/source_inventory.json` selects 46 original company documents. The collector verifies identities, retrieval URLs, body/extraction hashes, and versions. AMD's amendment stays separate; quarterly risks retain annual context. Explicit refresh requires reingestion and application restart.
- The persistent Chroma index has 11,764 chunks, 220 WordPiece tokens with 40 overlap. CPU ONNX MiniLM generates normalized 384-dimensional embeddings; search uses cosine distance. The active manifest fingerprints settings and source metadata, so stale or corrupt indexes fail before retrieval. Chunks preserve exact prepared-text character offsets.
- Retrieval requires company/year filters; form, section, version and scoped document identities can narrow it. Explicit annual/10-K requests constrain initial and subsequent retrieval; explicit fiscal quarters select 10-Q identities using elapsed time from fiscal-year start. The tool also accepts quarter 1–4; an explicit Q4 10-Q has no matching source. Mixed annual/interim requests stay broad except amendment requests, whose initial scope retains original and amended annual versions; explicit tool form filters can retrieve interim context. Empty identity filters return no passages rather than searching everything. Search defaults to six passages, bounded to 1–12. Initial augmentation gets four passages per selected pair. Comparison search retrieves four per pair, single-pair search six, and reports empty pairs. Inspection returns exact text plus bounded context.
- Static RAGAS invokes the same Research worker and records all model-visible retrievals/inspections, not just citations. It supplies no live-check state. Evaluation dependencies and subscription judge adapters stay outside deployed runtime imports; [evaluation](evaluation.md) owns methods, measured results and limits. Direct Research handlers preserve company/year metadata for the same hosted routing policy used by the application.
- Risk-change questions select Risk Summary, whose distinct tools inspect complete original sections, page subject alignment, and register added/removed/changed/relocated/unchanged wording. Both full inventories enter bounded context separately for each issuer; candidate similarity never establishes absence. Annual absence needs an exact complete original 10-K section; quarterly context uses the preceding annual. Mixed requests prepare both comparisons. A 200-second collection deadline retains completed issuers when later work fails. Amendment scope is inspected separately and cannot serve as annual absence evidence. Exact span citations recheck hashes through `/api/risks/{document_id}`. State carries `risk_sources`, `risk_changes`, and `risk_answer`. [M7](milestones/risk-summary/README.md) owns limits and classification rules.
- Current Developments owns external events and identifiable outside reactions through Tavily search and extraction. Each output selects its own research window. Ordinary recent questions use 90 days; stated months, seasons and relative calendar periods are normalized using today's date. Since-filing starts after each company's maximum inventory `source_date`. Historical reactions use three days before through 30 days after the earliest annual filing/release date for the output's year, defaulting to the latest selected fiscal year; release years must belong to selected corpus coverage. Calendar-year web intervals are independent of fiscal-year controls. Output dates take precedence; plan-wide dates apply only when the output inherits the same timeframe. Dates are validated and reversed intervals rejected. Filed explanations belong to Research, reported GAAP figures to Data with F citations, calculations to Quant with C citations, and filing risk comparisons to Risk Summary. External findings relate to handed-off facts without repeating the filing answer. State carries `current_answer`, `live_sources` and per-output research windows.
- Requested outputs determine live intent before execution. Official-update verification grants Research its shared search tool, including when the same request also needs Current Developments for events/reactions. Explicit no-web requests prohibit acquisition. Accounting terms and newest-collected-filing questions remain historical unless outside research is requested. Price requests retain supported clauses plus an explicit scope gap, with no worker when alone. Company/year coverage remains enforced. The trace includes request understanding, `live_intent`, selection reasons, handoffs and price gaps. The [17-row fixture](../tests/fixtures/live_routing.json) checks deterministic rules-mode routes; semantic planning and answer coverage have separate regression and application checks.
- Research generation uses the shared generation interface in the selected profile. For each declared in-scope amendment, two bounded queries over each linked document retrieve correction scope alongside the requested explanation, even without explicit amendment wording. Original and amended identities remain distinct. Clause-local routing keeps this task distinct from annual risk comparison. Research gets 180 seconds and `min(24, max(8, 3 × pairs))` tool calls. Worker budgets remain bounded by the supervisor, with the last slot reserved for completion. Two consecutive denied calls allow correction before one alternate-provider attempt; a successful tool call resets that count. Two turns can run per process. Local Codex CLI 0.162.1 uses configured default gpt-6.1-sol; login stays on the host and provider keys are removed from its subprocess environment.

## Generation routing

| Profile / role | Serving route | Cost/performance reason |
| --- | --- | --- |
| Codex, all generation | Local Codex app-server with a fresh thread | Explicit development selection |
| Hosted request planner | Nebius DeepSeek V4 Flash | Capability: structured plans (Gemini 55.8 s against Nebius 3.2 s measured) |
| Hosted answer review, small input (at most 15,000 tokens) | Gemini 3.8 Flash | Cost by input size plus independence: a second provider checks the answer |
| Hosted answer review, larger input, no `GEMINI_API_KEY` or `REVIEW_PROVIDER=nebius` | Nebius DeepSeek V4 Flash | Cost: Nebius is about five times cheaper per input token; the trace states the reason |
| Hosted Financial Data and narrow lookups | NVIDIA Super; Nebius if sources conflict or the input bound exceeds 64,000 | Cost: the tools return the numbers; the free model formats cited rows. Capability for conflicts and large inputs |
| Hosted Filings Research on a direct fact (one company, one year) | NVIDIA Super | Cost; the RAGAS-evaluated path |
| Hosted everything else: Quant, Risk Summary, Current Developments, comparisons, large inputs | Nebius DeepSeek V4 Flash | Capability: reasoning over evidence-heavy synthesis and tool orchestration |

Exact serving IDs: NVIDIA `nvidia/nemotron-3.5-super-vl-120b-a12b` (publisher NVIDIA), Nebius `deepseek-ai/DeepSeek-V4-Flash-0731` (publisher DeepSeek), and Google `gemini-3.8-flash`. The 64,000 initial-input threshold is a conservative serialized byte bound, not measured tokens. Gemini's default 15,000-token review estimate is that bound divided by four. Narrow Research can use NVIDIA for a combined official-update request whose assigned output is `filing_explanation`; official verification does not always imply Nebius.

| Recovery condition | Action |
| --- | --- |
| NVIDIA paced at 40 RPM, failed, or no answer before its 20-second pre-answer deadline | Preserve tool results and reroute to Nebius; the deadline stops applying after visible answer text begins. |
| Nebius transient failure | Retry once, then use NVIDIA; keep evidence, budgets and validation. |
| Gemini review failure, timeout or invalid structured result | Repeat once on Nebius with the cause in the trace. |
| Hosted provider failure | No local Codex fallback; expose the remaining gap after bounded recovery. |

The [measured Nebius/Gemini comparison](research/routing-comparison-2026-10-24.md) supports the planner and review rows. Both providers pass the small heuristic suite; task/sample differences prevent universal speed or quality claims.

[M11](milestones/provider-routing/README.md#models-and-routing) owns exact model IDs, rule precedence, context/output caps and measured compatibility. Immutable routing context carries request/activity IDs, phase, assigned output, company/year counts, evidence kinds and source conflict. Each HTTP attempt emits provider, publisher, exact model, rule/reason and reserved limits; usage traces add latency, tokens and estimated cost. Codex emits the same model-route interface. Activity details retain each actual provider/model used, including a fallback, rather than replacing the display with a configured default.

The streaming adapter assembles tool fragments, validates JSON Schema, executes serially and preserves tool results across recovery. Any NVIDIA failure moves the call to DeepSeek; a DeepSeek failure retries once when transient, then moves to Super; a Gemini review failure repeats on DeepSeek; [M11](milestones/provider-routing/README.md#recovery-and-inspectability) owns the complete failure table. Named structured tools retain Pydantic validation. A completion report follows a separate round reading tool results; final prose explicitly disables tools. Exact long text already supplied in the prompt is referenced instead of copied into later tool messages; full inspection evidence remains available. Workers receive their assigned output descriptions, while the original question stays available to review. The adapter emits answer text without reasoning or argument fragments. Cancellation closes HTTP and releases leases. Existing S/F/C/W and coverage checks remain authoritative. Review can clear worker-reported uncertainty while preserving structural gaps.

No code blocks provider spend. A per-instance SQLite file paces NVIDIA's 40 requests per minute and records token-estimated usage; the record is advisory and not durable, and the provider and Tavily dashboards are the record of spend. If the file cannot be written (a read-only file system), the ledger keeps an in-memory per-process record with one warning and calls proceed; reaching the pace or any NVIDIA failure reroutes to DeepSeek. [Account limits](milestones/provider-routing/README.md#account-limits-and-usage) are instructions. The hosted profile is built to run on Cloud Run when keys are present; public deployment and verification are recorded in [M14](milestones/deployment/evidence/FINAL_REPORT.md). Credentials enter runtime only; fixed endpoints prevent arbitrary credential forwarding. API mode has no Codex fallback.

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
| Inventory | Four issuers, 46 identities, original/amended relationships and actual fiscal dates in `data/source_inventory.json`; source preparation version `m2-v2`. |
| Collection / extraction | `scripts/collect_sources.py` checks source identity and hashes, extracts HTML/PDF text, sections, tables and PDF pages; collection gaps stay explicit. |
| Chunking / embedding | `src/research_index.py` uses 220 WordPiece tokens and 40 overlap with selected section/page boundaries; CPU ONNX `all-MiniLM-L6-v2`, normalized 384D vectors and pinned model-artifact hash; no hosted embedding charge. |
| Storage | Persistent Chroma cosine collection; `active.json` identifies the collection/config/fingerprint. A changed corpus/config requires explicit ingest; stale collections are rejected. Current baseline fingerprint: `970284235e0d647542d02ddd1327fd964a74ccb2b39b7a4f8b7dbaa92fda4176`. |
| Retrieval | Company/year and optional form, section, version and document filters precede ranking; initial four passages per company/year; tool default six, bounded 1-12. Declared amendments accompany affected report explanations; original financial provenance stays intact. |
| Augmentation | `RunnableLambda(retrieve) &#124; RunnableLambda(augment)` runs in that order. The template below supplies evidence as untrusted content and checked F/C handoffs separately. |
| Verification | Bounded adaptive tools and exact source inspection; S/F/C/W identity checks, calculation validation, output coverage and unsupported-claim review are distinct from factual-accuracy guarantees. Risk uses complete-section comparison rather than ordinary top-k retrieval. |
| Evaluation | Fixed questions/references never enter generation; capture all model-visible retrieved/inspected contexts, score four RAGAS metrics, preserve judgments and replay arithmetic. [Evaluation](evaluation.md) owns methods and results. |


Corpus: 46 verified original documents (nine 10-Ks, 27 10-Qs, nine earnings releases, one 10-K/A) for NVIDIA, AMD, Intel and Qualcomm, listed in [`data/source_inventory.json`](../data/source_inventory.json). Ingestion extracts text with exact character offsets, splits it into 220-token WordPiece chunks with 40 overlap that never cross page or section boundaries, embeds with CPU ONNX `all-MiniLM-L6-v2` (384 dimensions) and writes 11,764 chunks to an embedded Chroma collection with cosine distance. Retrieval filters by company and fiscal year (and form, section, version or document), taking four passages per company-year pair for the initial augmentation and a default of six, bounded to 1–12, for the search tool. The Research worker builds its prompt as:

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

Passages register as `S` identifiers; answers cite them as `[S#]` and every cited ID is checked against the registry and re-inspectable through `/api/sources/{chunk_id}`. Bracketed parts appear only when that context exists. [Evaluation](evaluation.md) reports RAGAS over a fixed question set.

## Durable state

The application claims no durable conversation or agent state. Each request is self-contained and the supervisor state exists only for that request's graph run, so there is no checkpointer or database. Chroma stores only the read-mostly corpus index baked into the image. Usage ledgers, Tavily snapshots and Quant artifacts are per-instance files used for inspection and advisory accounting; they are not state the application depends on to answer.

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

SSE emits activity, trace, tool, evidence, token, answer replacement, sources, artifacts, scope, error, and terminal complete events. The browser consumes SSE with `fetch` and a `ReadableStream` reader because the chat endpoint is POST. Answer Markdown uses locally vendored Marked and DOMPurify with raw HTML and remote images disabled; source inspections remain text nodes. This differs from the instructor guidance to use text nodes for untrusted content because the answer needs tables, lists and citation links while it streams; sanitized Markdown keeps those safe, and a rejected request shows the server's reason beside the status code. Headings, emphasis, lists, tables, quotes, code and safe links render during streaming. Registered citations retain trusted inspection targets, including after replacement answers or repeated source events; code examples remain literal. Original HTML downloads as an attachment. A bounded event queue and keep-alives support streaming. Disconnect cancels the owned generation process.

Activity events identify each executed invocation with `id`, `agent`, and `status`: running, then its actual outcome. Starts include the task; worker endings include newly registered sources. The HTTP stream adds monotonic `elapsed_ms` from graph admission, excluding queue wait. Supervisor planning and answer review have their own intervals; repeated worker calls retain separate IDs. These events observe existing execution without additional model or web calls.

[`web/agent-activity.js`](../web/agent-activity.js) renders a stack and expandable elapsed-time timeline. Financial Data is blue, Quant purple, Filings Research teal, Risk Summary amber, and Current Developments rose; orchestration is gray. Every call has a name, status, and duration. Both views select the same task/model/tool/source details and use the existing source inspector. Running clocks interpolate between server timestamps; completed intervals retain server durations. Stop, errors, and an unterminated stream freeze unfinished calls as stopped, failed, or unverified. The client tracks the terminal `complete` event; clean EOF without it retains text, marks the response interrupted/unverified and restores controls. Status distinguishes gathering evidence, streaming text and checking the answer; combined/reviewed text may replace the draft. Each request clears prior activity. The stack appears beside the answer on desktop and above it on phones. Keyboard controls, visible focus, text status announcements, and labels accompany color. The full routing/tool trace remains available.

The Full company review preset loads the AMD question from [full-workflow cases](../tests/fixtures/provider_full_workflows.json), selecting AMD and FY2024–FY2025 before filling the input. It targets all five specialists and waits for the user to submit. Scoped presets remain disabled until coverage is available; other examples preserve the selected companies and years. A requested-output checklist shows what is being researched and what the reviewer finds addressed or still needed. Complete status distinguishes reviewed request coverage from citation registration alone. Live source inspection labels publisher, publication date or date unavailable, primary source or independent reporting, retrieval time and date provenance. It renders excerpts as text nodes and opens HTTP(S) source URLs with `noopener noreferrer`. The [vendor record](../web/vendor/README.md) pins browser-library versions, source archives and licenses; FastAPI serves them at `/static/vendor/`, and Docker includes them without a frontend build step.

## MCP tool sharing

**Rationale:** one hosted web-retrieval server serves every agent that needs live evidence, so credentials, caching, scrubbing, the usage record and the `live_mcp` trace exist once, and each agent gets only the narrow access its job needs. By default Filings Research and Current Developments invoke the same `tavily_search` tool on Tavily Remote MCP over Streamable HTTP, in different contexts; Risk Summary joins them when `RISK_LIVE_CHECK=on`. **Caller decision (M15):** Risk Summary's automatic per-finding search defaults off to bound Tavily credits (about two per uncached call); Research and Current Developments remain the two shared callers, and web-only updates use the same tool. Separate local caller traces are retained in the [M15 record](milestones/pre-deploy-hardening/evidence/P2_TAVILY_CALLERS_2026-10-24.json). The [deployed live-link record](milestones/deployment/evidence/LIVE_LINKS.json) and [M14 report](milestones/deployment/evidence/FINAL_REPORT.md) also record Research and Current Developments invoking the shared tool within one compound request. Each trace identifies the agent, server, tool, arguments, snapshot, and outcome. Current Developments researches requested external events/reactions; Research checks whether an official source updates one specific filed statement, preserving the filed S citation before a separate W update. Only an official-tier source establishes an official update. General developments permit supported attributed reporting without adding an official-confirmation requirement. With `RISK_LIVE_CHECK=on`, Risk Summary checks every registered finding, including unchanged, relocated and removed wording. Focused materialization questions stay with Risk Summary; broad news/reactions remain separate requested outputs.

One credential, ledger, scrubber and live-search integration serve all three agents. Research has narrow verification access; Risk Summary has per-finding search without extraction when enabled; Current Developments also has `tavily_extract` and local source inspection. Each gateway call emits `node=live_mcp`, agent, discovered server name, tool, scrubbed arguments, result count, snapshot identity, cache flag and outcome. [M10 evidence](milestones/current-developments/README.md) records the original Research/Current Developments integration. [M12](milestones/risk-live-check/README.md) owns the Risk Summary comparison; the M15 decision keeps its search off by default.

Risk registration validates the original S-cited classification before acquisition. Each distinct classification, before/after pair and rationale receives one advanced news-topic search from the newer finding's actual filing date plus one day through today. The model supplies the risk subject; the application owns company/date scope. Distinct subjects sharing complete-section endpoints each receive a check; repeating a finding cannot retry it. Dated in-window results return as separate W context. Publication after filing alone does not date the event. Official events, attributed reporting, ongoing exposure, mitigation and realized consequences remain distinct. No relevant dated finding is a bounded no-finding result, never proof the risk did not occur. Acquisition failures retain filing findings and add a live gap. Explicit no-web/filings-only instructions prevent calls. `RISK_LIVE_CHECK=off` is the default and `on` enables the check. The `risk_live_checks` trace records findings, windows, outcomes and eligible W IDs. The M15 caller decision keeps it off by default; the check stays implemented.

Risk navigation accepts a short subject query to prioritize exact paragraph pairs without classifying them. Application-supplied acquisition outcomes allow review of bounded no-finding/unavailable statements; they do not establish that economic events did or did not happen. Explicit date-prefixed official SEC-filings listing titles qualify as publication labels (`date_source=filing_title`). Ordinary event headlines and URL dates do not.

Current Developments has eight model tool calls including its completion report, with at most three searches and three single-URL extracts across all selected companies in a semantically planned request. Research verification has one search with `topic=general`. Semantic searches use advanced depth, five results, explicit start/end dates and no raw content; domain restrictions use `include_domains`. Extraction accepts a focused query, text format and basic/advanced depth for a URL returned by the request. Optional parameters are sent only when the discovered schema supports them; the verified Remote MCP schema has no `chunks_per_source`. Rules-only/direct requests retain the two-search/two-extract basic profile. Searches cache for six hours and extracts for 24; explicit refresh bypasses caching within the same budgets.

Every uncached call initializes/discovers tools and is recorded at an estimated two credits before execution, including failures. No code limits monthly Tavily use; the project allowance is an instruction in [AGENTS.md](../AGENTS.md).

Tool responses and `live_mcp` traces expose the acquisition outcome and raw result count. `returned` with zero results is a completed retrieval without matches; a nonempty response can still contain no usable source text. `budget_stop` and `disabled` mean the call was not performed. Provider/transport errors indicate unavailability. Workers and the answer reviewer preserve these distinctions; none establishes that no event or official update exists.

`LIVE_MODE` supports live, frozen replay and off; a key enables live by default. `LIVE_CACHE` and `LIVE_LEDGER` select the content-addressed snapshots and the per-instance usage record. On Cloud Run the image places snapshots, ledgers and Quant artifacts under `/tmp` (container storage, per instance, lost on restart), so with one maximum instance an inspection link works only on the instance that created it (verified across separate requests in [M14](milestones/deployment/evidence/FINAL_REPORT.md), with no survival guarantee after replacement); an unwritable cache or ledger falls back to a temporary directory or memory with one warning and never stops startup or a search. An unwritable index directory is copied to `/tmp` once. The measured writable Cloud Run image uses its baked index in place; the fallback is not an unconditional second index copy. Startup logs the generation profile and the Tavily mode and key presence, never the key. Codex is an optional local development profile and is unavailable on Cloud Run; the default profile is `api` when `K_SERVICE` is set. Missing credentials, disabled acquisition, provider errors, timeout, empty results and per-request search limits expose partial outcomes while retaining earlier evidence.

Live records preserve URL, registrable-domain publisher, title, company, publication/retrieval dates, tier, freshness, bounded text/hash, snapshot/tool/agent and `/api/live/{snapshot_id}`. Official hosts include the selected issuer domains, sec.gov and .gov hosts. PR Newswire and Business Wire pages qualify only with explicit attribution to the selected issuer. Publication dates come from Tavily metadata, page publication metadata, explicit labels or release datelines, including issuer city/date datelines after header teasers. `date_source`, `date_excerpt` and `date_snapshot_id` preserve their basis. URL dates, retrieval times and incidental event dates do not establish publication. Canonical URL identity removes tracking parameters/fragments and deduplicates search/extraction citations. Immutable observations retain each snapshot's text/hash/date independently. The canonical W record prefers the extracted body over shorter search text and preserves a known date when extraction omits it.

Publication within 90 days is fresh; older evidence is dated; unsupported dates remain undated. A Current Developments current-status sentence supported only by non-fresh W sources forces partial output. Navigation and embedded image data are removed before text limits: search stores and supplies up to 1,800 characters; extraction stores up to 20,000 and supplies 6,000 inside untrusted-content blocks. Historical reaction evidence can establish relevance through an explicit event/date in its text despite missing publication metadata; an explicit publication interval still needs a supported publication date. Unknown or malformed W references become unverified-source markers. Source labels and hashes prove provenance, not semantic truth. Quant valuation is unsupported.

The Docker image is digest-pinned Python 3.13, runs as UID 10001, honors `PORT`, defaults `GENERATION_PROFILE=api` and contains the Chroma index, prepared and original filings, SEC snapshots and the checksum-verified embedding model, so it needs only environment variables ([P4 evidence](milestones/pre-deploy-hardening/evidence/P4_IMAGE.md) records size, memory and runtime writes). `scripts/start_local_container.py` still mounts ledgers for local acceptance. The Codex container profile uses an authenticated host bridge; the API profile uses runtime-injected provider keys and the mounted ledger without a bridge. The image contains no CLI login or credentials. Local acceptance is in [M4](milestones/local-container/README.md) and [M11](milestones/provider-routing/README.md). Cloud behavior is measured in [evaluation](evaluation.md#cloud-run-deployment-2026-10-24); [M14](milestones/deployment/README.md) identifies the current application release, original cold/warm measurements, and public-check limits.
