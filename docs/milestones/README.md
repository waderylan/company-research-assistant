# Milestones

This is the authoritative implementation order and status. Completed records link measured evidence and retain its original release identity. M15–M17 were completed before M14; their numeric labels do not imply execution order. [Submission](../submission.md) tracks the remaining personal reflection, final archive, and upload.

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
| M11 | [Provider routing](provider-routing/README.md) | Policy m11-v3 deployed: Nebius, NVIDIA, optional capped Gemini review; earlier m11-v2 acceptance retained |
| M12 | [Risk Summary live check: implement and compare](risk-live-check/README.md) | Verified locally; matched comparison complete; caller decision made in M15 (Risk Summary search off by default) |
| M13 | [Experience and evaluation](experience-evaluation/README.md) | Static RAGAS measured locally and through Cloud Run; broader workflow evidence and scoring limits documented |
| M14 | [Deployment and submission](deployment/README.md) | [Grading-readiness release](deployment/evidence/GRADING_READINESS_RELEASE_2026-10-27.md) deployed and checked at revision `csci599-a2-00016-geq`, 100% traffic; A10 quotation acceptance, reflection approval, final export and submission remain |
| M15 | [Pre-deploy hardening](pre-deploy-hardening/README.md) | Verified locally; probes, image, routing, RAGAS rerun and documents in [FINAL_REPORT](pre-deploy-hardening/evidence/FINAL_REPORT.md) |
| M16 | [Deploy-safety cleanup](deploy-safety/README.md) | Verified locally: read-only container starts and answers; precedes M14 |
| M17 | [Submission documentation audit](documentation-audit/README.md) | Verified locally: two independent audits and fixes; precedes M14 |
| C1 | [Codebase cleanup](cleanup/README.md) | Verified locally |

The implementation contract is in [architecture](../architecture.md). Formal scores and deployment results belong in [evaluation](../evaluation.md) when measured. Further milestones require Rylan Wade's feedback and authorization.
