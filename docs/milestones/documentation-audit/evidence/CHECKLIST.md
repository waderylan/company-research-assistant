# Submission checklist (assignment §5 and §7.2)

Status: **Met**, **Partial** or **Missing**. "Pending M14" marks items that need the deployed service. Evidence is `file:line` at the commit that wrote this table; counts before and after the audit are at the end.

## §5 submission items

| # | Item | Where | Evidence | Status |
| --- | --- | --- | --- | --- |
| 5.1 | Live deployment URL | ignored `.cloud-run-url` | [M14 report](../../deployment/evidence/FINAL_REPORT.md), public root 200 and captured public answers | Met |
| 5.2 | Source archive, pinned `requirements.txt`, `.env.example` | `scripts/export_submission.py`, `requirements.txt`, `.env.example` | `scripts/export_submission.py:1`; archive inspected in the M15 report | Met |
| 5.3a | Orchestration diagram | `docs/architecture.md` | `docs/architecture.md:5` | Met |
| 5.3b | Agent responsibilities and tool access | `docs/architecture.md` | `docs/architecture.md:63` | Met |
| 5.3c | LLM routing table by dimension | `docs/architecture.md`, M11 page | `docs/architecture.md:115` | Met |
| 5.3d | RAG pipeline shape (corpus, chunking, k, template) | `docs/architecture.md` | `docs/architecture.md:135` | Met |
| 5.3e | Durable-state statement | `docs/architecture.md` | `docs/architecture.md:152` | Met |
| 5.3f | State schema | `docs/architecture.md` | `docs/architecture.md:46` | Met |
| 5.4a | RAGAS four metrics | `docs/evaluation.md` | `docs/evaluation.md:5`, `docs/evaluation.md:43` | Met |
| 5.4b | Latency: retrieval, LLM, total, TTFT, cold vs warm | `docs/evaluation.md` | [M14 measurements](../../deployment/evidence/MEASUREMENTS.json), natural idle and matched warm; static-worker timing breakdown | Met |
| 5.4c | Cost per query | `docs/evaluation.md`, `README.md` | `docs/evaluation.md:134`, `README.md:159` | Met |
| 5.4d | Provider comparison | `docs/evaluation.md`, M11 page, research note | `docs/evaluation.md:61` (summary and per-provider table), `docs/research/routing-comparison-2026-10-24.md` | Met (after the audit fix; Partial before) |
| 5.5 | PROCESS_LOG.md | `PROCESS_LOG.md` | template | Partial (Rylan Wade writes the 200–300 words) |
| 5.6 | README: setup, run, deploy, providers, cost and access | `README.md` | `README.md:11`, `:52`, `:134`, `:159` | Met |

## §7.2 rubric lines

| Criterion | Line | Evidence | Status |
| --- | --- | --- | --- |
| Orchestration | LangGraph graph compiles and executes | `src/supervisor.py:1006`, `tests/test_supervisor.py` | Met |
| Orchestration | Supervisor pattern, 3+ agents, distinct tools and prompts | `docs/architecture.md:63` | Met |
| Orchestration | Routes on state fields; worker failure does not crash | `src/supervisor.py:792`, `docs/architecture.md:46` | Met |
| Orchestration | State schema documented | `docs/architecture.md:46` | Met |
| RAG | Chroma ingestion with documented chunking | `docs/architecture.md:135`, `src/research_index.py:101` | Met |
| RAG | Retrieve, augment, generate | `src/research_workflow.py:221`, `:288` | Met |
| RAG | Citations to source chunks | `docs/architecture.md:135` | Met |
| RAG | RAGAS numbers over a fixed set | `docs/evaluation.md:5`, `:43` | Met |
| Routing | Two or more providers | `src/provider_policy.py:35` | Met |
| Routing | Decision inspectable in UI or trace | `web/index.html:347`, `docs/architecture.md:115` | Met |
| Routing | Rationale documented | `docs/architecture.md:115`, M11 page | Met |
| Frontend | SSE stream to a vanilla page | `main.py:371`, `web/index.html` | Met |
| Frontend | Visible routing decision per turn | `web/index.html:347` | Met |
| Frontend | Inspectable trace | `web/index.html:352` | Met |
| Frontend | Citations linked to sources | `web/index.html:348` | Met |
| Deployment | Live Cloud Run URL answers arbitrary queries | [55 public probes and four fresh simultaneous questions](../../deployment/evidence/FINAL_REPORT.md); documented query failures remain | Met |
| Deployment | Cold start without failure | [Natural idle cold capture](../../deployment/evidence/COLD_IDLE.json), HTTP 200 and complete cited answer; artificial re-enablement failure recorded separately | Met |
| Deployment | Credentials outside source | `Dockerfile`, `README.md:134` | Met |
| Deployment | README deploy commands a TA can run | Verified README deployment path and helper scripts; replace project/billing identifiers for another project | Met |
| Deployment | Durable state, if claimed | `docs/architecture.md:152` | Met (no claim) |
| MCP sharing | One MCP server, two or more agents, same tool in different contexts | `docs/architecture.md:185` | Met |
| MCP sharing | Rationale documented | `docs/architecture.md:185` | Met |

## Counts

Before the audit: 29 Met, 4 Partial, 3 Missing (36 rows; the three Missing rows and two of the four Partial rows are deployment-dependent or Rylan Wade's own).

After the audit fixes: 30 Met, 3 Partial, 3 Missing. The M15 finish-up round (probe reruns and three fixes) changes no row: no row depends on a probe verdict.

After the M14 deployment follow-up: **35 Met, 1 Partial, 0 Missing**. The remaining Partial is Rylan Wade's personal process log. These counts concern checklist evidence; they do not mean every public probe passes.

UI-first startup follow-up, 2026-10-25 UTC (`b4640e2`): deployment-dependent rows 5.1, 5.4b and the Deployment cold-start row remain Met. [New report](../../deployment/evidence/STARTUP_REPORT.md) records a natural idle shutdown, a different instance serving the next page, a successful question during initialization, three warm questions and all eight completed public regressions. [Measurements](../../deployment/evidence/STARTUP_MEASUREMENTS.json) retain the timings and spend basis. README uses commit-specific image tags and the verified deployment helper. The counts and personal process-log requirement are unchanged.
