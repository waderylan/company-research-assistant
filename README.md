# Company Research Assistant

Company Research Assistant brings company filings, reported financial figures, calculations, and dated news into a single research workspace. It is intended for finance students, junior analysts, and self-directed investors investigating a company's performance and disclosures.

A research question can require several kinds of evidence: a passage from an annual report, a financial figure from a different period, a calculation, and an announcement published after the filing. The assistant combines those materials in an answer while keeping their sources, dates, and reporting periods visible.

![A company research answer with citations, research activity, and the supporting filing passage](docs/milestones/deployment/evidence/CHROME_PUBLIC.png)

*Recorded research session showing an answer, research activity, and a supporting filing passage.*

## Research capabilities

| Research task | Product behavior |
| --- | --- |
| Explain a disclosure | Retrieves the relevant filing passages and cites the statements used in the answer. |
| Compare financial performance | Presents reported figures with their periods and units, then calculates requested changes. |
| Review risk disclosures | Compares sections from different reports and retains quotations from both versions. |
| Investigate subsequent developments | Adds dated news and official updates, separate from the historical filing evidence. |

Questions can combine these tasks. A company review might examine a filed explanation, check the related financial figures, and investigate what happened after publication. A narrower request can restrict the answer to filings alone.

## Research workflow

The workspace accepts a company question in ordinary language and shows research activity as the answer arrives. The resulting answer includes citations and identifies requested information that could not be supported.

For example, research into AMD's annual-filing amendment can start by establishing which statement was corrected and comparing it with the original report. A broader question can then request related financial observations and dated official updates. The amendment's stated correction remains separate from subsequent reporting.

Other supported questions include:

> Compare NVIDIA's FY2024 and FY2025 revenue and calculate the growth rate.

> What changed in Intel's annual risk disclosures between FY2024 and FY2025? Quote both versions.

## Source and calculation review

Filing citations open the passages supporting a claim. Financial citations identify the reported figure, its unit, and its reporting period. This makes it possible to distinguish a quoted disclosure from a financial figure or a later news report.

Calculations retain the inputs used to produce the result. Readers can inspect those inputs and download the output, allowing a reported percentage change or comparison to be checked against the underlying figures. Partial answers identify missing evidence instead of presenting the request as fully resolved.

## Research coverage

Filing research covers NVIDIA, AMD, Intel, and Qualcomm for FY2024 and FY2025, plus FY2026 for NVIDIA. Fiscal years follow each company's reporting calendar. Other public companies receive labeled web-only research.

Each request is self-contained. The product supports company research; trading, live-price monitoring, valuation, and personal portfolio recommendations are outside its scope.

---

Built by Rylan Wade. [Developer notes](AGENTS.md).
