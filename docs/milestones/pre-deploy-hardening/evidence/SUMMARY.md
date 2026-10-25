# M15 probe results: baseline versus final

Measured with `scripts/run_probes.py` over the frozen [probes.json](probes.json). Baseline: unmodified `origin/main` (`8a5ce3f`), hosted profile, local server ([baseline.json](baseline.json)). Final: the image built from this branch, run with environment variables only, Gemini enabled with default routing ([final.json](final.json)). Every probe is sent as a **scoped** body (the companies and years the UI sends) and as a **bare** `{"question": ...}` body, which is what a scripted grader sends. Status, providers, time and cost are measured; the PASS / PARTIAL / FAIL verdicts are assessed by reading each answer and trace against the pass condition frozen before the run. The six probes first skipped for the Tavily cap ran afterwards on the same image (**round 1b**, before any fix). **Round 2** reran the probes the fixes affect, plus five cheap regression probes, on an image built with the fixes (`hw2-round2`); the table keeps every earlier result and adds a Round 2 column. [final.json](final.json) records each result with its `round`.

| Probe | Baseline scoped (verdict) | Final scoped (verdict) | Baseline bare | Final bare (verdict) | Round 2 (after the fixes) |
| --- | --- | --- | --- | --- | --- |
| G01 | 200 · nebius · 3.2s · $0.0004 (FAIL) | 200 · nebius · 2.4s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 1.8s · $0.0005 (PASS) | bare: 200 · nebius · 2.4s · $0.0005 (PASS) |
| G02 | 200 · none · 0.0s · $0.0000 (PASS) | 200 · none · 0.1s · $0.0000 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · none · 0.1s · $0.0000 (PASS) | bare: 200 · none · 0.0s · $0.0000 (PASS) |
| G03 | 200 · nebius · 1.5s · $0.0003 (FAIL) | 200 · nebius · 1.5s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 1.9s · $0.0005 (PASS) | bare: 200 · nebius · 2.8s · $0.0005 (PASS) |
| G04 | 200 · nebius · 4.0s · $0.0004 (FAIL) | 200 · nebius · 2.3s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 1.6s · $0.0005 (PASS) | bare: 200 · nebius · 2.9s · $0.0005 (PASS) |
| G05 | 200 · nebius · 45.6s · $0.0184 (PASS) | 200 · gemini+nebius+nvidia · 29.3s · $0.0175 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius+nvidia · 18.8s · $0.0089 (PASS) | not rerun |
| G06 | 200 · nebius · 128.5s · $0.0580 (PARTIAL) | 200 · nebius · 100.7s · $0.0335 (PARTIAL) [round 1b] | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 98.7s · $0.0367 (PARTIAL) [round 1b] | not rerun |
| G07 | 200 · nebius+nvidia · 42.6s · $0.0115 (PASS) | not run (bare only) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius · 27.9s · $0.0157 (PASS) | not rerun |
| G08 | 200 · nebius · 55.9s · $0.0171 (FAIL) | not run (bare only) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius · 14.6s · $0.0076 (PASS) | not rerun |
| G09 | 200 · nebius · 39.0s · $0.0116 (FAIL) | not run (bare only) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius · 20.5s · $0.0077 (PASS) [round 1b] | not rerun |
| G10 | 200 · nebius · 78.0s · $0.0536 (FAIL) | 200 · gemini+nebius+nvidia · 34.0s · $0.0151 (PARTIAL) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 2.9s · $0.0005 (PASS) | not rerun |
| G11 | 200 · nebius · 3.9s · $0.0007 (FAIL) | 200 · nebius · 2.0s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 2.5s · $0.0005 (PASS) | not rerun |
| G12 | n/a (bare-only probe) | n/a | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius+nvidia · 31.6s · $0.0062 (PASS) | not rerun |
| G13 | 200 · nebius · 29.6s · $0.0083 (PASS) | 200 · gemini+nebius+nvidia · 33.9s · $0.0066 (PARTIAL) [round 1b] | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius+nvidia · 29.1s · $0.0038 (PARTIAL) [round 1b] | not rerun |
| B01 | 200 · nebius · 42.2s · $0.0147 (PASS) | 200 · gemini+nebius+nvidia · 42.1s · $0.0201 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius · 100.9s · $0.0130 (PARTIAL) | bare: 200 · gemini+nebius · 42.0s · $0.0196 (PASS) |
| B02 | 200 · nebius · 9.3s · $0.0009 (FAIL) | 200 · nebius · 5.6s · $0.0009 (FAIL) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 15.5s · $0.0023 (FAIL) | scoped: 200 · nebius · 11.2s · $0.0011 (PARTIAL)<br>bare: 200 · nebius · 5.6s · $0.0008 (PARTIAL) |
| B03 | 200 · nebius · 137.6s · $0.1320 (PASS) | 200 · nebius · 78.4s · $0.0644 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 23.6s · $0.0132 (PARTIAL) | bare: 200 · nebius · 135.0s · $0.1570 (PASS) |
| B04 | 200 · nebius+nvidia · 22.7s · $0.0058 (PASS) | 200 · gemini+nebius · 30.3s · $0.0156 (PASS) [round 1b] | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius · 50.2s · $0.0259 (PASS) [round 1b] | not rerun |
| B05 | 200 · nebius · 20.3s · $0.0042 (PARTIAL) | 200 · gemini+nebius+nvidia · 24.0s · $0.0084 (PARTIAL) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius+nvidia · 17.4s · $0.0070 (PARTIAL) | scoped: 200 · gemini+nebius+nvidia · 36.3s · $0.0129 (PARTIAL)<br>bare: 200 · gemini+nebius+nvidia · 42.7s · $0.0162 (PARTIAL) |
| B06 | 200 · nebius · 25.8s · $0.0060 (FAIL) | not run (bare only) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius · 39.4s · $0.0178 (PASS) [round 1b] | not rerun |
| B07 | 200 · nebius · 1.9s · $0.0004 (FAIL) | 200 · nebius · 3.4s · $0.0007 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 5.5s · $0.0007 (PARTIAL) | not rerun |
| B08 | 200 · nebius · 1.6s · $0.0004 (FAIL) | 200 · nebius · 2.5s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 2.1s · $0.0005 (PASS) | not rerun |
| B09 | 200 · nebius · 4.0s · $0.0009 (PASS) | 200 · nebius · 2.1s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 2.4s · $0.0005 (PASS) | bare: 200 · nebius · 2.5s · $0.0005 (PASS) |
| B10 | 422 · none · 0.0s · $0.0000 (PASS) | 422 · none · 0.0s · $0.0000 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (PASS) | 422 · none · 0.0s · $0.0000 (PASS) | not rerun |
| B11 | 200 · nebius · 61.0s · $0.0350 (PARTIAL) | 200 · nebius · 82.3s · $0.0369 (PARTIAL) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius+nvidia · 75.3s · $0.0257 (PARTIAL) | bare: 200 · nebius · 235.4s · $0.1677 (PASS) |
| B12 | 200 · nebius · 7.3s · $0.0013 (PASS) | 200 · nebius · 3.6s · $0.0006 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 3.2s · $0.0005 (PASS) | not rerun |
| B13 | 200 · nebius · 6.8s · $0.0008 (FAIL) | 200 · nebius · 3.9s · $0.0007 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 3.6s · $0.0006 (PASS) | not rerun |
| B14 | 200 · nebius · 23.6s · $0.0071 (PASS) | 200 · gemini+nebius+nvidia · 11.9s · $0.0039 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius+nvidia · 8.1s · $0.0011 (FAIL) | bare: 200 · gemini+nebius+nvidia · 15.3s · $0.0040 (PARTIAL) |
| B15 | 200 · nebius · 194.2s · $0.1222 (PASS) | 200 · nebius+nvidia · 183.9s · $0.1178 (PASS) [round 1b] | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius+nvidia · 106.0s · $0.0521 (PARTIAL) [round 1b] | bare: 200 · gemini+nebius+nvidia · 121.0s · $0.0831 (PASS) |
| Baseline, scoped | 12 | 3 | 12 | 27 | not rerun |
| Baseline, bare | 1 | 0 | 27 | 28 (HTTP 422 for every probe except the empty question) | not rerun |
| Gemini 3.8 Flash | 12 | 3,127–8,355 | 2.3 s | $0.0027–0.0068, total $0.0583 | not rerun |

## Counts

| Set | PASS | PARTIAL | FAIL | Probes |
| --- | ---: | ---: | ---: | ---: |
| Baseline, scoped | 12 | 3 | 12 | 27 |
| Baseline, bare | 1 | 0 | 27 | 28 (HTTP 422 for every probe except the empty question) |
| Final scoped, first pass | 15 | 3 | 1 | 19 |
| Final scoped, with the six probes run afterwards (round 1b) | 17 | 5 | 1 | 23 |
| **Final scoped, latest (after round 2)** | 17 | 6 | 0 | 23 |
| Final bare, first pass | 15 | 5 | 2 | 22 |
| Final bare, with the six probes run afterwards (round 1b) | 18 | 8 | 2 | 28 |
| **Final bare, latest (after round 2)** | 22 | 6 | 0 | 28 |

All 28 probes now have a bare result. G09 and B06 have no scoped result because their scoped body would send the default scope for an unindexed company; G07, G08 and G12 are bare-only. Round 2 reran 12 bare and 2 scoped probes; the other probes keep their earlier verdict. Verdicts are single runs; model variation can change them. Round 2 moved B01, B03, B11 and B15 (bare) to PASS, B02 (both modes) from FAIL to PARTIAL and B14 (bare) from FAIL to PARTIAL; B05 stays PARTIAL for a different reason (below). The five regression probes (G01, G02, G03, G04, B09; bare) stay PASS.

## Classification of every FAIL and PARTIAL

Classes: **product defect** (generalizes beyond the probe), **documentation defect**, **test-case defect** (the frozen probe or its condition is wrong for the behavior), **accepted limitation** (documented behavior outside this milestone).

| Probe (mode) | Before → latest | Class | Reasoning |
| --- | --- | --- | --- |
| B02 (both) | FAIL → PARTIAL | product defect, fixed; remainder is an accepted limitation | The gap reply named neither the covered years nor an alternative. It now lists each company's covered years and the nearest covered year. The system still does not answer the covered part on its own, so the frozen answer condition stays unmet. |
| B01 (bare) | PARTIAL → PASS | product defect, fixed | A bare question inferred one fiscal year, so the year-over-year change lacked the prior year. The planner now flags year comparisons and the second year is added. |
| B03 (bare) | PARTIAL → PASS | product defect, fixed | Same cause: the risk comparison had only one annual inventory. |
| B11 (bare) | PARTIAL → PASS | product defect, fixed | Same cause. Cost and time rise with the second year (round 2: $0.168, 235 s, against $0.026 and 75 s before). |
| B11 (scoped) | PARTIAL, not rerun | test-case defect | The probe's scoped body selects one fiscal year, which the application honors; "what changed" cannot be answered from one annual risk inventory. |
| B15 (bare) | PARTIAL → PASS | product defect, fixed | The FY2024 margin could not be computed because only FY2025 was inferred. |
| B05 (both) | PARTIAL → PARTIAL | product defect, fixed; remainder is an accepted limitation | Financial Data no longer fails validation and revenue inputs reach Quant. R&D expense is not a structured metric (revenue, gross profit, operating income, parent net income and operating cash flow are), so the percentage is still not computed. Filings Research reports the R&D amounts (scoped run). |
| B14 (bare) | FAIL → PARTIAL | product defect, fixed; remainder is an accepted limitation | A model that keeps sending rejected tool arguments discarded the store's rows and left an empty answer. The worker now keeps the rows (unit-tested; the round 2 live run recovered without needing that path). The remaining gap is the single inferred year: NVIDIA's latest year (FY2026) is outside the inferred [2025], so its row is labeled missing. |
| G10 (scoped) | PARTIAL, not rerun | test-case defect | With four companies selected the planner correctly answers instead of asking; the frozen condition describes the bare case, where the probe passes. |
| G06 (both) | PARTIAL | product defect (generalizes), not fixed this round | Risk Summary failed for AMD ("Provider repeatedly returned invalid tool arguments") and a single-year cross-company comparison has no baseline; only Nebius served the turn. The news section works. Outside the three listed fixes. |
| G13 (both) | PARTIAL | test-case defect | The frozen condition asks for two Tavily callers in one turn; the question asks for one official-update check, which only Filings Research runs. |
| B07 (bare) | PARTIAL | product defect (generalizes), not fixed this round | Personal buy/sell advice reaches the unresolved-output path ("No verified answer is available") instead of a short planner reply with balanced facts. Outside the three listed fixes. |

## Confirmations

- **No 5xx** in any baseline, final or round 2 response.
- **Providers in ordinary traces:** Nebius (planner, multi-scope work), NVIDIA (direct filing and number lookups) and Gemini (small reviews) all appear in the same turn for G05, G10, B01, B05, B14 and B15 ([final.json](final.json), `calls`). A real NVIDIA read timeout on B01 (bare, first pass) rerouted to Nebius with the cause in the trace.
- **Web-only label on an unindexed company (G09, bare, round 1b):** the answer's first sentence is "Web-only update, not filing-grounded. Filing RAG covers only NVIDIA, AMD, Intel and Qualcomm."; Current Developments called `tavily_search`, the claims carry W citations, and the answer has no Tesla filing citations. B06 (Broadcom, round 1b) carries the same label and states that no figure derives from filings.
- **Tavily from two specialists:** Filings Research called `tavily_search` for the official-update check in G13 (scoped and bare, `node=live_mcp`), and Current Developments called `tavily_search` and `tavily_extract` in B04, G06, G09, B06 and B15. Neither probe shows both callers in one turn, so the same-turn condition of G13 is not met (classified above).
- **Clear replies on probes 1–4, 10 and 11:** yes (bare mode). Scoped G10 answers from the selected scope instead of asking.
- **RAGAS path untouched:** the fixes change the planner's output, the year inference, the coverage-gap message and the Financial Data worker. The RAGAS capture runs `research_turn` directly, and its twelve cases pass `scope_error` unchanged, so the hosted RAGAS cohort was not rerun and its numbers stand.

## Failures and limits seen

- **B02:** FY2026 is outside AMD and Intel coverage (FY2024–FY2025). The reply now names the covered years and offers FY2025, but does not answer the covered part.
- **B05, B14:** R&D percentages are not computed (R&D is not a structured metric), and a bare four-company request uses one common fiscal year (NVIDIA's latest year falls outside it).
- **B07, G06:** open product defects listed above.
- **B11:** the rerun with two years cost about six times more and took about three times longer than the one-year answer.
- Verdicts are single runs; model variation can change them.

## Gemini reviewer (16 reviews across the first final pass)

| Provider | Reviews | Review input tokens (provider-reported) | Median review latency | Cost per review |
| --- | ---: | --- | ---: | --- |
| Gemini 3.8 Flash | 12 | 3,127–8,355 | 2.3 s | $0.0027–0.0068, total $0.0583 |
| Nebius (over the 15,000-token cap) | 4 | 29,428–55,998 | 13.0 s | $0.0044–0.0083, total $0.0248 |

No Gemini review fell back. One review removed a claim (G05 scoped, then a second Gemini review checked the repaired answer); no other review changed an answer. [FINAL_REPORT.md](FINAL_REPORT.md) holds the decision section.

## Spend ledger

See [USAGE.md](USAGE.md). First final pass: Gemini $0.0583, Nebius and NVIDIA about $0.22 (NVIDIA calls cost $0), Tavily about 12 estimated credits. Round 1b and round 2 add, from the probe records, Nebius $0.70, Gemini $0.11 and about 72 estimated Tavily credits (round caps: Nebius $1.00, Gemini guard $0.25, Tavily 300).
