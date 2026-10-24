# M15 probe results: baseline versus final

Measured with `scripts/run_probes.py` over the frozen [probes.json](probes.json). Baseline: unmodified `origin/main` (`8a5ce3f`), hosted profile, local server ([baseline.json](baseline.json)). Final: the image built from this branch, run with environment variables only, Gemini enabled with default routing ([final.json](final.json)). Every probe is sent as a **scoped** body (the companies and years the UI sends) and as a **bare** `{"question": ...}` body, which is what a scripted grader sends. Status, providers, time and cost are measured; the PASS / PARTIAL / FAIL verdicts are assessed by reading each answer and trace against the pass condition frozen before the run.

| Probe | Baseline scoped (verdict) | Final scoped (verdict) | Baseline bare | Final bare (verdict) |
| --- | --- | --- | --- | --- |
| G01 | 200 · nebius · 3.2s · $0.0004 (FAIL) | 200 · nebius · 2.4s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 1.8s · $0.0005 (PASS) |
| G02 | 200 · none · 0.0s · $0.0000 (PASS) | 200 · none · 0.1s · $0.0000 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · none · 0.1s · $0.0000 (PASS) |
| G03 | 200 · nebius · 1.5s · $0.0003 (FAIL) | 200 · nebius · 1.5s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 1.9s · $0.0005 (PASS) |
| G04 | 200 · nebius · 4.0s · $0.0004 (FAIL) | 200 · nebius · 2.3s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 1.6s · $0.0005 (PASS) |
| G05 | 200 · nebius · 45.6s · $0.0184 (PASS) | 200 · gemini+nebius+nvidia · 29.3s · $0.0175 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius+nvidia · 18.8s · $0.0089 (PASS) |
| G06 | 200 · nebius · 128.5s · $0.0580 (PARTIAL) | not run (credit cap) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | not run (credit cap) |
| G07 | 200 · nebius+nvidia · 42.6s · $0.0115 (PASS) | not run (bare only) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius · 27.9s · $0.0157 (PASS) |
| G08 | 200 · nebius · 55.9s · $0.0171 (FAIL) | not run (bare only) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius · 14.6s · $0.0076 (PASS) |
| G09 | 200 · nebius · 39.0s · $0.0116 (FAIL) | not run (credit cap) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | not run (credit cap) |
| G10 | 200 · nebius · 78.0s · $0.0536 (FAIL) | 200 · gemini+nebius+nvidia · 34.0s · $0.0151 (PARTIAL) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 2.9s · $0.0005 (PASS) |
| G11 | 200 · nebius · 3.9s · $0.0007 (FAIL) | 200 · nebius · 2.0s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 2.5s · $0.0005 (PASS) |
| G12 | n/a (bare-only probe) | n/a | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius+nvidia · 31.6s · $0.0062 (PASS) |
| G13 | 200 · nebius · 29.6s · $0.0083 (PASS) | not run (credit cap) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | not run (credit cap) |
| B01 | 200 · nebius · 42.2s · $0.0147 (PASS) | 200 · gemini+nebius+nvidia · 42.1s · $0.0201 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius · 100.9s · $0.0130 (PARTIAL) |
| B02 | 200 · nebius · 9.3s · $0.0009 (FAIL) | 200 · nebius · 5.6s · $0.0009 (FAIL) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 15.5s · $0.0023 (FAIL) |
| B03 | 200 · nebius · 137.6s · $0.1320 (PASS) | 200 · nebius · 78.4s · $0.0644 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 23.6s · $0.0132 (PARTIAL) |
| B04 | 200 · nebius+nvidia · 22.7s · $0.0058 (PASS) | not run (credit cap) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | not run (credit cap) |
| B05 | 200 · nebius · 20.3s · $0.0042 (PARTIAL) | 200 · gemini+nebius+nvidia · 24.0s · $0.0084 (PARTIAL) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · gemini+nebius+nvidia · 17.4s · $0.0070 (PARTIAL) |
| B06 | 200 · nebius · 25.8s · $0.0060 (FAIL) | not run (credit cap) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | not run (credit cap) |
| B07 | 200 · nebius · 1.9s · $0.0004 (FAIL) | 200 · nebius · 3.4s · $0.0007 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 5.5s · $0.0007 (PARTIAL) |
| B08 | 200 · nebius · 1.6s · $0.0004 (FAIL) | 200 · nebius · 2.5s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 2.1s · $0.0005 (PASS) |
| B09 | 200 · nebius · 4.0s · $0.0009 (PASS) | 200 · nebius · 2.1s · $0.0005 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 2.4s · $0.0005 (PASS) |
| B10 | 422 · none · 0.0s · $0.0000 (PASS) | 422 · none · 0.0s · $0.0000 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (PASS) | 422 · none · 0.0s · $0.0000 (PASS) |
| B11 | 200 · nebius · 61.0s · $0.0350 (PARTIAL) | 200 · nebius · 82.3s · $0.0369 (PARTIAL) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius+nvidia · 75.3s · $0.0257 (PARTIAL) |
| B12 | 200 · nebius · 7.3s · $0.0013 (PASS) | 200 · nebius · 3.6s · $0.0006 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 3.2s · $0.0005 (PASS) |
| B13 | 200 · nebius · 6.8s · $0.0008 (FAIL) | 200 · nebius · 3.9s · $0.0007 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius · 3.6s · $0.0006 (PASS) |
| B14 | 200 · nebius · 23.6s · $0.0071 (PASS) | 200 · gemini+nebius+nvidia · 11.9s · $0.0039 (PASS) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | 200 · nebius+nvidia · 8.1s · $0.0011 (FAIL) |
| B15 | 200 · nebius · 194.2s · $0.1222 (PASS) | not run (credit cap) | HTTP 422 · none · 0.0s · $0.0000 (FAIL) | not run (credit cap) |

## Counts

| Set | PASS | PARTIAL | FAIL | Probes |
| --- | ---: | ---: | ---: | ---: |
| Baseline, scoped | 12 | 3 | 12 | 27 |
| Baseline, bare | 1 | 0 | 27 | 28 (HTTP 422 for every probe except the empty question) |
| Final, scoped (run probes only) | 15 | 3 | 1 | 19 |
| Final, bare (run probes only) | 15 | 5 | 2 | 22 |

Six probes were not run in the final pass because the Tavily credit cap (100) left about 16 credits: G06, G09, G13, B04, B06 and B15. G07, G08 and G13's earlier evidence are described below.

## Confirmations

- **No 5xx** in any baseline or final response.
- **Providers in ordinary traces:** Nebius (planner, multi-scope work), NVIDIA (direct filing and number lookups) and Gemini (small reviews) all appear in the same turn for G05, G10, B01, B05 and B14 ([final.json](final.json), `calls`). A real NVIDIA read timeout on B01 (bare) rerouted to Nebius with the cause in the trace.
- **Same Tavily tool from two agents:** Current Developments called `tavily_search` in the final G07, G08 and B11 turns; Filings Research called it in the [P2 gate run](P2_TAVILY_CALLERS_2026-10-24.json) of G13 (official-update check, `node=live_mcp`, `agent=Filings Research`). G13 itself was not rerun in the final pass (credit cap), so no single final turn shows both callers.
- **Web-only label:** present as the first sentence on probe 8 in the final run and in the P2 gate run. **Probe 9 was not run after the change** (credit cap); its baseline answer carried no label.
- **Clear replies on probes 1–4, 10 and 11:** yes (bare mode). Scoped G10 answers from the selected scope instead of asking, which is acceptable because the UI had selected companies.

## Failures and limits seen

- **B02 (both modes):** FY2026 is outside AMD and Intel coverage, so the reply is a coverage-gap message about fiscal years instead of an answer for the covered years.
- **B14 (bare):** "Financial evidence validation failed" for the four-company revenue table; the scoped run passes. B05 shows the same Financial Data validation message for AMD and Intel and leaves the R&D percentages uncomputed (baseline B05 was also partial).
- **B01, B03, B11 (bare):** a bare question infers only the latest common fiscal year, so year-over-year or prior-year comparisons lack the earlier year (B01 revenue change, B03 and B11 risk comparison).
- **B07 (bare):** declines trading advice but through the unresolved-output path ("No verified answer is available"), not a short planner reply.
- Verdicts are single runs; model variation can change them.

## Gemini reviewer (16 reviews across the final run)

| Provider | Reviews | Review input tokens (provider-reported) | Median review latency | Cost per review |
| --- | ---: | --- | ---: | --- |
| Gemini 3.8 Flash | 12 | 3,127–8,355 | 2.3 s | $0.0027–0.0068, total $0.0583 |
| Nebius (over the 15,000-token cap) | 4 | 29,428–55,998 | 13.0 s | $0.0044–0.0083, total $0.0248 |

No Gemini review fell back. One review removed a claim (G05 scoped, then a second Gemini review checked the repaired answer); no other review changed an answer. [FINAL_REPORT.md](FINAL_REPORT.md) holds the decision section.

## Spend ledger

See [USAGE.md](USAGE.md). Final-run totals: Gemini $0.0583, Nebius and NVIDIA about $0.22 (NVIDIA calls cost $0), Tavily about 12 estimated credits.
