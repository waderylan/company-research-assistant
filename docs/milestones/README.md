# Milestones

This is the authoritative order and status. Completed records describe verified behavior and link evidence. Future records are engineering briefs: required behavior and acceptance checks are targets until verified.

| Milestone | Record | Status |
| --- | --- | --- |
| M1 | [Source feasibility](source-feasibility/README.md) | Verified |
| M2 | [Source preparation](source-preparation/README.md) | Verified; accepted |
| M3 | [Filings research](filings-research/README.md) | Verified; accepted |
| M4 | [Local container](local-container/README.md) | Verified |
| M5 | [Financial Data](financial-data/README.md) | Verified |
| M6 | [Financial Analysis / Quant](quant/README.md) | Verified |
| M7 | [Risk Summary](risk-summary/README.md) | Verified |
| M8 | [Buy-Side Analyst (removed)](buy-side-analyst/README.md) | Removed; evidence retained |
| M9 | [Supervisor cooperation](supervisor/README.md) | Verified locally; two independent reviews completed |
| M10 | [Current Developments](current-developments/README.md) | Verified locally; usefulness review passed |
| M11 | [Provider routing](provider-routing/README.md) | Policy m11-v3 implemented locally (Nebius, NVIDIA and a capped Gemini reviewer); earlier m11-v2 acceptance retained |
| M12 | [Risk Summary live check: implement and compare](risk-live-check/README.md) | Verified locally; matched comparison complete; caller decision made in M15 (Risk Summary search off by default) |
| M13 | [Experience and evaluation](experience-evaluation/README.md) | Static RAGAS implemented and measured; broader experience/agent checks remain |
| M14 | [Deployment and submission](deployment/README.md) | Deployment and UI-first startup verified with documented query limits; Rylan Wade's process log, final archive and submission remain |
| M15 | [Pre-deploy hardening](pre-deploy-hardening/README.md) | Verified locally; probes, image, routing, RAGAS rerun and documents in [FINAL_REPORT](pre-deploy-hardening/evidence/FINAL_REPORT.md) |
| M16 | [Deploy-safety cleanup](deploy-safety/README.md) | Verified locally: read-only container starts and answers; precedes M14 |
| M17 | [Submission documentation audit](documentation-audit/README.md) | Verified locally: two independent audits and fixes; precedes M14 |
| C1 | [Codebase cleanup](cleanup/README.md) | Verified locally |

The implementation contract is in [architecture](../architecture.md). Formal scores and deployment results belong in [evaluation](../evaluation.md) when measured. Further milestones require Rylan Wade's feedback and authorization.
