# M17 final report (2026-10-24)

Documents, diagrams and packaging checks only; no application code, tests, Dockerfile, recorded evidence or `PROCESS_LOG.md` changed. Archive source: `scripts/export_submission.py`. Basis: **measured** (a recorded run) or **in code**.

## Steps

| Step | Commit | Result |
| --- | --- | --- |
| 1 Milestone page and checklist | `2c249c6` | [CHECKLIST](CHECKLIST.md): 36 rows, 29 Met, 4 Partial, 3 Missing before the audit |
| 2 First teaching-assistant audit | (read-only) | Independent subagent over the extracted archive (this milestone's folder removed from its copy): Met 17, Partial 7, Missing 2 over its line items; 22 problems |
| 3 Fix pass | `98eb8e2`, this commit | Fixes below |
| 4 Verification | this commit | Second independent audit, then targeted checks (below) |

## What the audits found and what changed

First audit (22 problems), fixed in `98eb8e2` unless noted:
- README deploy block lacked the GCP prerequisites, the secret-accessor grant and `GCP_REGION`; added.
- `evaluation.md` had no timing table for the final rerun and no consolidated provider comparison; added per-provider call statistics, rerun timings, the Nebius/Gemini comparison and an explicit "Pending M14 deployment" slot.
- Contradictions: README said formal evaluation remained pending; deployment brief and architecture said the hosted profile "runs on Cloud Run"; reworded as M14's.
- Stale: a Tavily monthly stop described as current (now labeled historical); a branch reference not traceable in the archive (replaced by the freeze record); `.env.example` missed the provider base-URL overrides (added) and labelled README-only GCP variables.
- Not defects: the broken M17 link came from removing the milestone folder from the audited copy.
- Left as recorded: IMPLEMENTATION_PROMPT.md ships in the archive (it is the plan and evidence); test counts in earlier milestone records are as-of figures.

Second audit (21 line items: Met 16, Partial 4, Missing 1, which is `PROCESS_LOG.md`), fixed in this commit:
- `architecture.md` still said "pending selection" for the M12 comparison; the Financial Data row and diagram omitted the Nebius exception for conflicts and large inputs; added the Research/Financial Data to Nebius edges.
- `evaluation.md` did not label the earlier-run sections: the headline table now has both hosted rows, and the source-review, latency and cost sections state they cover 2026-10-22.
- README deploy loop now says the key values must be exported and `GEMINI_API_KEY` is optional; `.env.example` lists the NVIDIA model ID and the correct `GEMINI_REVIEW_EFFORT` default; the README gained a submission-archive section.
- Not changed: derived final-run statistics are computed from `final.json` (stated in the text); the diagram has no failure edge (the text documents failure handling).

## Verification

- Links: every relative Markdown link resolves except the references to `scripts/compare_providers.py`, which the recorded research note, the M15 report and the plan name and which is not in the repo (recorded evidence is not edited).
- Diagram: one Mermaid block, no node defined twice, no edge to an undefined node, valid quoting; checked by a script and by reading because `mermaid-cli` is not available offline.
- Commands: every script named in the README exists; `--help` runs for `research.py`, `export_submission.py` and `run_probes.py`.
- Milestone index covers M1–M17; the `.env.example` variables match a grep of `os.getenv`; stale phrases ("per-host", "NVIDIA removed", "pending selection") are gone, and "m11-v2" appears only to label the earlier run.
- Archive: 341 files, no `.env`, credentials or generated data; includes `README.md`, `docs/architecture.md`, `docs/evaluation.md`, `PROCESS_LOG.md` (template), `requirements.txt` and `.env.example`; matches assignment §5 item 2 (source zip excluding `.env`, generated vector-index artifacts and secrets, with pinned requirements and `.env.example`).
- The re-verification after the second fix pass used scripted and targeted checks rather than a third full audit.

## Code defects at the M17 audit

The year-inference and Financial Data validation items below were subsequently addressed in the pre-deploy finish-up commits; current deployment limitations are in M14.

### Historical findings

- `main.py` `provider_coordination` reports "local rate pacing and usage record" in `/api/runtime`; accurate but it does not say per instance.
- Bare questions infer the latest common fiscal year, and two years when the planner flags a comparison (fixed in the M15 finish-up round; probes B01, B03, B11 and B15 now pass). One year still applies across companies with different year labels (B14).
- Financial Data kept failing on some multi-company FY2025 requests (B05, B14 bare); the M15 finish-up round keeps the store's rows instead. B05 still cannot compute R&D percentages because R&D is not a structured metric.
- Recorded evidence says "43 requests" for the final run (USAGE.md, the M15 report); 43 were planned and 41 sent, and `evaluation.md` states 41.

## Pending

- M14 follow-up: [deployment evidence](../../deployment/evidence/FINAL_REPORT.md) now verifies public URL, natural-idle cold/warm latency, estimated operating cost, source/artifact links and both MCP callers. The three Missing deployment rows and two dependent Partial rows are rechecked; current counts are 35 Met, 1 Partial, 0 Missing.
- Rylan Wade: `PROCESS_LOG.md`, a 200–300-word reflection across four sections.
