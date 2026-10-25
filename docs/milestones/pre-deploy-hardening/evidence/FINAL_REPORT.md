# M15 final report (2026-10-24)

Author: Rylan Wade's project record. Branch `pre-deploy-hardening` from `origin/main` `8a5ce3f`. Evidence: [probes](probes.json), [baseline](baseline.json), [final](final.json), [SUMMARY](SUMMARY.md), [USAGE](USAGE.md), [P4 image](P4_IMAGE.md), [RAGAS rerun](RAGAS_2026-10-24.json). Basis tags: **measured** (a recorded run), **in code** (read in the source or tests), **assumption** (not verified).

## 1. Status by phase

| Phase | Commit | Gate |
| --- | --- | --- |
| Plan check | `e554280` (corrections in the plan file) | Subagent verified the plan against the code; 12 factual corrections applied, scope concerns recorded only |
| P0 baseline | `b8f56d9` | 28 probes frozen, 55 baseline requests recorded; 338 tests passed. **Met** |
| P1 API and logging | `22d4455` | Bare-question probe G12 returns a cited answer; 341 tests. **Met** |
| P2 planner scope, web-only, Tavily default | `de4f023` | Probes 1–4, 8–11 get sensible replies. Probe 7 Tavily from Current Developments; probe 13 from Filings Research (not one turn). **Met with that reading** |
| P3 routing (steering update: NVIDIA stays, capped Gemini reviewer) | `ef3b6db`, `813c2f7` (review fixes) | Simple RAG probe shows Nebius, NVIDIA and Gemini; an over-cap review shows Nebius with the cost reason; fake Gemini and NVIDIA failures reroute. **Met**; probes 6 and 7 not shown with all three providers (credit cap) |
| P4 image | `702972f` | Probes 5 and 7 answered from a mount-free container; no secrets. **Met** |
| P5 UI additions | `b2a80fd` | Browser check against the container shows models on cards, the routing summary and reroute reason. **Met** |
| P6 RAGAS rerun | `7347145` | Four metrics reported and replayed; scores fell, reported as measured. **Met** |
| P7 documents | `80dc53d` | Architecture, README, M11, M12, evaluation, project, index updated; link and path checks pass |
| P8 final run | this commit | Final probes, SUMMARY, export script. **Met after the finish-up round**: the six skipped probes ran (round 1b) and the probes the fixes affect reran (round 2) |

Plan and steering edits: `e554280` queued M16/M17; `22eb1c2` replaced the routing policy.

## 2. Unfilled

- **Live Cloud Run URL, cold/warm latency, deployed cost, durable-state test:** M14 (deployment-dependent; assignment §5 items 1 and the cold-start part of item 4, §7.2 Deployment).
- **PROCESS_LOG.md:** left as the template; Rylan Wade writes the 200–300 words.
- **Six skipped probes:** G06, G09, G13, B04, B06 and B15 ran in the finish-up round (the Tavily cap of 100 was a planning number; the round cap was 300). G09 shows the web-only label; no single turn shows two Tavily callers (see [SUMMARY](SUMMARY.md)).
- **Spend:** Gemini reached about $1.77 against the original $1.50 cap (one long-context check, $1.685) before the steering update; the new $0.30 budget used about $0.071. Tavily about 96 of 100 credits.
- **Mermaid** was validated by reading, not `mermaid-cli` (not available offline).
- **Open after round 2** (classified in [SUMMARY](SUMMARY.md)): G06 (Risk Summary failure for AMD, product defect), B07 (buy/sell advice reaches the unresolved path, product defect), B05 and B14 (R&D not a structured metric; one common inferred year), B02 (answers no covered part), G10 scoped and G13 (test-case defects). The year inference, Financial Data and coverage-gap fixes are in `37d41d6` and `f00ff41` and the commit after them; the hosted RAGAS cohort was not rerun because the Filings Research path is untouched.

## 3. Things to check (ranked by risk)

1. **Gemini billing.** Open https://aistudio.google.com/usage and compare with [USAGE.md](USAGE.md) (about $1.77 total).
2. **Memory on Cloud Run.** `docker ps -s` after `docker run` shows a 214 MB writable layer (the SQLite index is copied up); RSS about 440–615 MB; a 1 GiB service is tight. Use 2 GiB (README draft). Check: [P4_IMAGE.md](P4_IMAGE.md).
3. **Reviewer cap decision** (section 6): `REVIEW_GEMINI_MAX_INPUT_TOKENS` and `REVIEW_PROVIDER=nebius` in `.env.example`.
4. **Bare-question behavior.** `curl.exe -N -X POST http://127.0.0.1:8080/api/chat -H "Content-Type: application/json" -d '{"question": "Hello!"}'` after starting the server (README).
5. **Tavily credits.** Tavily dashboard against the ledger totals in USAGE.md.
6. **Financial Data validation failures.** Search `final.json` for "Financial evidence validation failed" (B05, B14 bare).
7. **Branch.** `git log --oneline origin/main..HEAD`.

## 4. Proof

Baseline = `origin/main` `8a5ce3f` ([baseline.json](baseline.json) or file:line there); now = [final.json](final.json), tests or file:line at HEAD. "Targets" means the change aims at the rubric line; no score is claimed.

| Item | Baseline | Now | Phase | Basis |
| --- | --- | --- | --- | --- |
| §5.1 live URL | none | none | – | M14 |
| §5.2 archive, pinned requirements, `.env.example` | no export script (absent at `scripts/`); `requirements.txt` pinned | `scripts/export_submission.py`; archive of 329 files, 2.30 MiB, no secret patterns, includes README, docs, PROCESS_LOG, requirements | P8 | measured |
| §5.3 diagram | Mermaid defines `Q[Quant]` twice (`docs/architecture.md:14,26`) | one diagram, unique nodes, state fields on edges | P7 | in code (read, not rendered) |
| §5.3 agent responsibilities and tools | scattered prose | agent table with tools, prompts, syllabus mapping | P7 | in code |
| §5.3 routing table by dimension | table, policy m11-v2 | policy m11-v3 table with dimensions | P3, P7 | in code |
| §5.3 RAG shape (corpus, chunking, k, template) | corpus/chunking/k in prose, no augmentation template | consolidated section with the template | P7 | in code |
| §5.3 durable-state statement | none | "no durable-state claim" section | P7 | in code |
| §5.3 state schema (also §7.2) | prose only | state schema table | P7 | in code |
| §5.4 RAGAS four metrics | 2026-10-22 results | rerun appended, four metrics, replay | P6 | measured |
| §5.4 latency, TTFT, cold vs warm | local timings; cold/warm pending | final-run per-probe TTFT and time in SUMMARY; cold/warm still pending | P8 | measured / pending |
| §5.4 cost per query, provider comparison | hosted RAGAS cost; M11 evidence | per-query costs in README and SUMMARY; Nebius/Gemini comparison note | P7 | measured |
| §5.5 PROCESS_LOG | template | template | – | Rylan Wade's |
| §5.6 README (setup, deploy, providers, cost) | setup and run only | adds coverage, providers, request log, draft deploy, cost, monitoring | P7 | in code |
| Orchestration: graph executes | tests pass | tests pass; 0 5xx in 43 final requests | P8 | measured |
| Orchestration: supervisor, 3+ agents with distinct tools and prompts | in code (`src/supervisor.py`) | documented table | P7 | in code |
| Orchestration: worker failure does not crash | tests | final B14 bare: Financial Data failed, graph answered | P8 | measured |
| RAG: Chroma, chunking, retrieve-augment-generate, citations | in code | unchanged; baked into the image | P4 | measured |
| RAG: RAGAS numbers | present | rerun | P6 | measured |
| Routing: two providers wired | NVIDIA + Nebius | + Gemini reviewer | P3 | measured |
| Routing: inspectable, not always one provider | traces and details | cards, routing summary, three providers in one turn | P3, P5 | measured |
| Routing: rationale documented | M11 table | dimensions per row, cap rationale | P7 | in code |
| Frontend: SSE, routing, trace, citations | present | adds model per card, summary line, rejection reason | P5 | measured |
| Deployment: URL, cold start | none | none | – | M14 |
| Deployment: env vars outside source, no credentials in image | runtime env | image has no `.env` or keys | P4 | measured |
| Deployment: README commands for a fresh project | none | draft commands, marked unverified | P7 | assumption |
| Deployment: durable state | no claim | explicit no-claim statement | P7 | in code |
| MCP sharing: one server, 2+ agents, different contexts | Research, Current Developments, Risk (auto) | Research and Current Developments by default, Risk optional; traces P2/P8 | P2, P7 | measured |
| MCP sharing: rationale | in architecture | explicit rationale and M12 caller decision | P7 | in code |
| Grader probes (bare body) | 27 of 28 return HTTP 422 | first pass 15 PASS, 5 PARTIAL, 2 FAIL of 22 run; latest after round 2: 22 PASS, 6 PARTIAL, 0 FAIL of 28 | P1, P2, round 2 | measured (verdicts assessed) |

## 5. Known limits, reviewer findings not applied, conflicts

- **Reviewer findings applied** (inside each phase's scope): P2 label guarantee, web-only scope checks, external-output gap, short-reply truncation; P3 call-time env reads, billing of failed Gemini calls, validation-counter reset; P4 `.gcloudignore` runs paths and `__pycache__`.
- **Reviewer findings not applied (risks):** P2 planner failure or `REQUEST_PLANNER=rules` falls back to the ticker path for unindexed companies; non-research scopes can drop a researchable part (prompt-mitigated); a second review after a Gemini failure retries Gemini; the Quant artifact folder grows unbounded per instance; Chroma opens read/write so 214 MB is copied up; two orphan segment directories remain in the image index (32 MB).
- **Conflicts with the repo:** commit `36a2400` does not apply to this base (re-implemented); `scripts/export_submission.py` did not exist (written); the runtime data directories were absent and came from the sibling working tree; the ONNX path comes from chromadb; the Dockerfile and `.dockerignore` were allowlists; "Hosted" label also appears in `web/index.html`; policy rows 4 and 5 conflict for a single-company filing explanation (treated as direct, NVIDIA); the review cap compares `input_bound // 4` because the bound is bytes; probe 7 cannot show two agents (only Current Developments calls Tavily there); `scripts/compare_providers.py` named by the research note is not in the repo.
- **Final-run interpretation:** the 3-call Gemini limit covered the P3 live checks; the P8 run observed real reviews under a $0.25 guard.

## 6. Gemini reviewer decision

Data: the 16 reviews in [final.json](final.json), 12 on Gemini and 4 on Nebius.

- **Input sizes:** Gemini reviews had 3,127–8,355 provider-reported input tokens (estimated cap input 4,200–11,700); Nebius reviews had 29,428–55,998, all far over the 15,000 cap (no review fell between 8,400 and 29,000 tokens).
- **Counts:** 12 Gemini, 4 Nebius (cost reason: input over the cap). No fallback, timeout or invalid structure occurred.
- **Latency:** median 2.3 s on Gemini against 13.0 s on Nebius (Nebius reviews were 3–7x larger).
- **Cost:** Gemini $0.0583 total, $0.0049 per review on average; the 4 Nebius reviews cost $0.0248 total ($0.0062 average). A Gemini review at the cap would cost about $0.011.
- **Answer changes:** one review removed one claim (G05 scoped, after which a second Gemini review checked the repaired answer); the other 15 changed nothing and flagged no unsupported claims.
- **`REVIEW_PROVIDER=nebius`:** a unit test confirms every review routes to Nebius with the reason "Gemini disabled", and the P4 container run with that setting used Nebius for all reviews.
- **Recommendation: keep the 15,000-token cap.** Small reviews run in about 2 s at about half a cent with an independent provider; large reviews would cost 4–5x more on Gemini for a latency gain, and a 30k-token review at Gemini rates is about $0.026 against $0.006 on Nebius. Move the cap to about 30,000 only if review latency on mid-size inputs (29–36k-token reviews took 8–21 s on Nebius) matters more than that cost. Revert only if independent verification is not wanted: the data show the review changed one answer in 16.

## 7. Handoff list for M14

- **Environment and secrets:** `GENERATION_PROFILE=api`, `RISK_LIVE_CHECK=off`, `REVIEW_PROVIDER`, `REVIEW_GEMINI_MAX_INPUT_TOKENS`; `NEBIUS_API_KEY`, `NVIDIA_API_KEY`, `GEMINI_API_KEY`, `TAVILY_API_KEY` from Secret Manager (README draft).
- **Memory and concurrency:** start at 2 GiB and concurrency 4; measure copy-up and RSS on Cloud Run.
- **Budget alerts:** Google Cloud budget, Google AI Studio, Nebius and Tavily dashboards.
- **Cold/warm latency:** `min-instances=0` cold start (image 1.76 GB) against warm; record TTFT.
- **Quant artifact and snapshot links across instances:** per-instance files under `/app/artifacts`; with several instances a link can miss. Pin `--max-instances 1` for the demo or accept it.
- **Public-URL probes:** rerun [probes.json](probes.json) with `scripts/run_probes.py --base <url>` and the credit guard.
- **Write PROCESS_LOG.md:** Rylan Wade's own 200–300-word reflection across four sections.
