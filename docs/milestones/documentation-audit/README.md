# M17 — Submission documentation audit

Owner: Rylan Wade. The [milestone index](../README.md) owns status and order. This documentation-only increment follows [M16](../deploy-safety/README.md) and precedes [M14](../deployment/README.md). It audits the documents a grader reads against assignment §5 and §7.2 and removes stale or contradictory statements.

## Outcome

- Every assignment §5 item (except the live URL) and §7.2 rubric line maps to the file and section that satisfies it, in the [checklist](evidence/CHECKLIST.md).
- A read-only teaching-assistant pass over the exported archive finds no missing item and no stale statement.

## Scope

- Documents, diagrams and packaging checks only. No application code, tests, Dockerfile, recorded evidence or `PROCESS_LOG.md` changes; a code defect found by a document check is recorded, not fixed.
- One audit pass (an independent subagent given only the assignment and the extracted archive), one fix pass, one verification pass.
- The archive comes from `scripts/export_submission.py` and is checked against assignment §5 item 2.

## Out of scope

Provider, Tavily and Cloud Run calls; deployed latency, cold start and the public URL (M14); the process log.

## Acceptance

1. The checklist has no Missing item other than the deployment-dependent ones, each marked "pending M14".
2. The second audit finds zero Missing items and zero stale statements.
3. The archive excludes `.env`, credentials and generated data, and includes `README.md`, `docs/architecture.md`, `docs/evaluation.md`, `PROCESS_LOG.md`, `requirements.txt` and `.env.example`.

Evidence: [checklist](evidence/CHECKLIST.md), [final report](evidence/FINAL_REPORT.md).
