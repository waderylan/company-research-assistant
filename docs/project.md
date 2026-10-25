# Public-Company Research Assistant

Owner: Rylan Wade. The [assignment](reference/assignment/Assignment_2_Description.md) governs deliverables.

The assistant answers what changed in a company's filings, whether the numbers support the explanation, and what remains uncertain. Answers show dates, source passages, exact financial observations, and checked calculations. The initial audience is finance students, junior analysts, and self-directed investors.

The selected companies are NVIDIA (NVDA), AMD, Intel (INTC), and Qualcomm (QCOM). The [inventory](../data/source_inventory.json) contains 46 verified documents: nine 10-Ks, 27 Q1–Q3 10-Qs, nine Q4/full-year releases, and AMD's FY2025 10-K/A. An official mirror and its SEC original share one document identity. The index contains 11,764 chunks. These are historical windows, not a latest-report claim.

| Company | Fiscal year | Actual start → end |
| --- | --- | --- |
| NVIDIA | 2024 | 2023-01-30 → 2024-01-28 |
| NVIDIA | 2025 | 2024-01-29 → 2025-01-26 |
| NVIDIA | 2026 | 2025-01-27 → 2026-01-25 |
| AMD, Intel | 2024 | 2023-12-31 → 2024-12-28 |
| AMD, Intel | 2025 | 2024-12-29 → 2025-12-27 |
| Qualcomm | 2024 | 2023-09-25 → 2024-09-29 (53 weeks) |
| Qualcomm | 2025 | 2024-09-30 → 2025-09-28 (52 weeks) |

Fiscal labels do not imply matching calendar periods. Comparisons display the actual dates. Qualcomm's reported gross profit is derived from revenue minus cost of revenue. AMD's amendment corrects FY2025 MD&A language and stays separate from the original filing.

The application has a LangGraph supervisor and five specialists: Filings Research, Financial Data, Financial Analysis / Quant, Risk Summary, and Current Developments. [Milestones](milestones/README.md) give the authoritative implementation state. Additional companies and reporting formats require source checks and feedback.

The assistant handles self-contained requests. `question` alone is enough: companies and fiscal years are inferred, greetings, off-domain and contextless requests get a short planner reply, and public companies outside the four get a labeled web-only update that is not filing-grounded. It does not retain a conversation across turns, trade, or recommend a personal portfolio. Current Developments uses Tavily Remote MCP for recent events and identifiable outside reactions, with a separate research window for each requested output. Fiscal-year controls select historical filings and numbers. Filings Research shares search for an official update when a request verifies a filed statement. Explicit no-web instructions prevent acquisition. The supervisor preserves requested outputs independently of worker selection, and a separate reviewer checks the original question and cited answer before completion. Unsupported claim spans are removed and the repaired answer receives one bounded recheck; remaining evidence gaps stay explicit. Market prices and valuation are outside scope. Implemented system and agent capabilities are explained locally. [Architecture](architecture.md) defines evidence, timeframe and completion rules.

Local development uses Python 3.13 and uv. The default Codex profile supplies subscription generation; the explicit API profile routes planning and evidence-heavy synthesis to Nebius DeepSeek, narrow lookups and direct filing facts to NVIDIA, and small answer reviews to Gemini 3.8 Flash (optional key; Nebius reviews larger inputs) through hosted endpoints. [Provider routing](milestones/provider-routing/README.md) defines model identities, inspectable rules and account limits. The local Codex login stays on the host and is not a deployed credential. The public Cloud Run service and deployed evaluation are recorded in [M14](milestones/deployment/evidence/FINAL_REPORT.md). The bounded checks retain explicit product failures and do not establish universal answer accuracy.

With `RISK_LIVE_CHECK=on`, Risk Summary also uses Tavily for every registered risk finding, with separate dated context after that finding's newer filing; web evidence never changes the filed classification. The default is off: Filings Research's official-update check and Current Developments are the two shared Tavily callers (M15 caller decision). [M12](milestones/risk-live-check/README.md) owns the comparison.

The runnable service, provider routing, shared MCP, formal RAGAS report, and deployed checks are present. [Submission](submission.md) tracks the remaining personal reflection, final archive after committed edits, and Brightspace upload. [Evaluation](evaluation.md) records the measured results and their limits.

Static Filings Research has a fixed, source-reviewed RAGAS suite with separate development, held-out and hosted results in [evaluation](evaluation.md). Explicit filing forms and fiscal quarters narrow retrieval before semantic ranking; mixed source requests retain their broader scope.

The main integration release `86633da` combines the hardening, deployment, and UI-first startup branches. Its application code is unchanged from `b4640e2`; that source commit includes verification and documentation. Source `1fb53df` added the original AMD Full company review preset. The current [reliability follow-up](milestones/deployment/evidence/RELIABILITY_2026-10-25.md) repairs tool/citation handling and three NVIDIA annual MD&A boundaries, and adds a shorter five-specialist Company research brief. [M14](milestones/deployment/README.md) separates these checks from earlier cold/warm and formal RAGAS measurements.
