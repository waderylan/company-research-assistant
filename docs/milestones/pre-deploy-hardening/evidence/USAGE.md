# M15 usage ledger

Caps for this job (outside RAGAS): Gemini $1.50, Nebius $1.50, Tavily 100 credits. Costs are token estimates from provider usage; Tavily credits are the local ledger's estimate of 2 per uncached call (`artifacts/live/usage.sqlite3`, cumulative). Provider dashboards are the authoritative record.

| Date | Phase | Gemini USD | Nebius USD | Tavily credits | Notes |
| --- | --- | --- | --- | --- | --- |
| 2026-10-24 | P0 baseline (28 probes, 55 requests) | 0 | see baseline.json | 66 | NVIDIA calls cost $0 (free endpoint). Tavily cap is 100; 34 credits remain for P1-P8. |
| 2026-10-24 | P1 gate (G12) | 0 | 0.0101 | 0 | RISK_LIVE_CHECK=off |
| 2026-10-24 | P2 gates (G01-G04,G07-like,G08,G10-G13,B07-B09,B12 live) | 0 | ~0.05 | 12 (cumulative ledger 78) | web-only G08 x2, G13 x2 |
| 2026-10-24 | P3 live checks: Gemini probe (4 calls), G05 review, long-context risk comparison (AMD+INTC FY2024-25) | ~1.70 (long-context turn alone 1.685: 31 Gemini rounds at 40-90k input tokens) | ~0.01 | 0 | GEMINI CAP $1.50 EXCEEDED; live Gemini calls stopped. Rule 'input over 40k tokens -> Gemini' routes every round of large risk comparisons to the 5-10x costlier provider. |
| 2026-10-24 | P3 live check 1 (planned): one simple RAG turn (QCOM FY2025 segments), review on Gemini with reasoning_effort=low | max est. $0.042 per review call (15,000 input tokens x $0.75/M + 8,192 output incl. hidden thinking x $3.75/M); expected ~$0.005; at most 2 review calls this turn | ~0.01 Nebius/NVIDIA | 0 | budget $0.30 / 3 calls: check 1 <= 2 calls, check 2 = 1 call (~$0.011 expected, max $0.042) |
| 2026-10-24 | P3 live check 1 (done): QCOM FY2025 segments turn; Gemini review, 5,540 input tokens, effort=low, 1.8 s | 0.0044 | 0.0005 | 0 | 1 of 3 Gemini calls used |
| 2026-10-24 | P3 live check 2 (planned): one synthetic review near the 15,000-token cap, direct generation.stream | max est. $0.042 (15,000 input tokens x $0.75/M + 8,192 output x $3.75/M); expected ~$0.011 | 0 | 0 | 2 of 3 Gemini calls |
| 2026-10-24 | P3 live check 2 (done): synthetic review, 11,611 input tokens, 2.3 s | 0.0088 | 0 | 0 | 2 of 3 Gemini calls; new-budget total ~$0.013 of $0.30 |
| 2026-10-24 | P8 final probe run (planned): built container, Gemini enabled (default routing), reviews logged per probe | expected 10-20 Gemini reviews x ~$0.005-0.009 = $0.05-0.15; each review max $0.042 (15,000 input tokens x $0.75/M + 8,192 output x $3.75/M); the runner stops the run if recorded Gemini cost reaches $0.25 | Nebius/NVIDIA ~$0.3-0.5 | est. <= 12 (guard; ~16 remain of 100) | Tavily probes G06, B04, B06, B15 are not run (credit cap); G07, G08, G09, G13 run in bare mode while the guard allows. Interpretation: the 3-call Gemini limit covered the P3 live checks; P8 must observe real reviews, bounded by the $0.25 guard |
| 2026-10-24 | P8 final probe run (done) | 0.0583 | ~0.22 (NVIDIA $0) | ~12 est. (B11 bare also used 2 calls) | 43 requests; G09, G13, G06, B04, B06, B15 not run (credit cap); new Gemini budget used about $0.071 of $0.30 (checks $0.013 + final $0.058) |

## Totals for the job (token-based estimates; provider dashboards are authoritative)

- **Gemini:** about $1.77 in total. About $1.70 was spent before the steering update (one long-context check of $1.685 plus small probes), over the original $1.50 cap; the new budget of $0.30 used about $0.071.
- **Nebius:** about $0.9 (baseline run $0.51, P1–P6 checks, final run about $0.22); under the $1.50 cap.
- **Tavily:** about 96 estimated credits (native ledger 78, container checks about 6, final run about 12); under the 100-credit cap. Uncached calls are estimated at two credits each.
- **RAGAS:** four hosted question-runs cost about $0.0036; the judge ran on the Codex subscription.
| 2026-10-24 | M16 read-only container check (planned): G12 filing question and G13 official-update question, bare bodies, Gemini review enabled | max est. $0.042 per Gemini review (expected ~$0.006), up to 2 reviews | Nebius/NVIDIA ~$0.03 | ~2-4 est. (one search expected; running estimate before this check ~96 of 100) | G13 chosen because it uses one search; if the estimate would pass 100 the run stops |
| 2026-10-24 | M16 read-only container check (done): G12 (Gemini review) and G13 (Filings Research official update) | 0.0057 | ~0.006 | 2 est. | total about 98 of 100 Tavily credits |

## Finish-up round (round 2)

Caps for this round: Tavily 300 credits (the earlier 100 was a planning number; AGENTS.md allows 2,000 project-wide, about 300 used on 2026-10-20 plus about 98 from M15 to M17), Nebius $1.00, Gemini no new live calls beyond the runner's per-run guard of $0.25. The earlier Gemini overage (about $1.77 against the $1.50 cap) stands as already stated above.

| Date | Step | Gemini USD | Nebius USD | Tavily credits | Notes |
| --- | --- | --- | --- | --- | --- |
| 2026-10-24 | Step 1 (planned): G06, G13, B04, B15 scoped and bare; G09, B06 bare; local container `hw2-final`, default routing | expected $0.03-0.08; per review max $0.042 (15,000 input tokens x $0.75/M + 8,192 output x $3.75/M); runner stops at $0.25 | expected $0.35-0.50 (baseline costs for these probes were $0.0058-0.1222 each on Nebius) | expected 20-50 (2 credits per uncached call); runner guard 150 | run budget well inside the round caps |
| 2026-10-24 | Step 1 (done): G06, G13, B04, B15 scoped and bare; G09, B06 bare (10 records) | 0.0703 | 0.2799 (includes one unneeded B06 rerun, $0.0327, made because a progress read raced the runner's file write) | 64 est. (includes 10 for that rerun) | Round total so far: Gemini $0.07 of the $0.25 guard |
| 2026-10-24 | Diagnostics: two traced requests (B14 bare, B05 scoped) to find the Financial Data failure cause | ~0.01 | ~0.01 | 0 | Not probe records |
| 2026-10-24 | Step 4 (planned): rerun B01, B03, B11, B15, B05, B14 bare; B02, B05 scoped; regression G01, G02, G03, G04, B09 bare; image with the fixes (`hw2-round2`) | expected $0.04-0.08; per review max $0.042; runner stops at $0.25 | expected $0.15-0.30 (B15 bare was $0.052 before; two fiscal years may raise it) | expected 10-20 (only B15 searches); runner guard 150 | all inside the round caps |
| 2026-10-24 | Step 4 (done): round 2 reruns and the B14 rerun after the exception fix | 0.042 | 0.424 | 8 est. | Probe records only. Round total with step 1, the duplicate B06 rerun and two diagnostics: Gemini about $0.12 (guard $0.25), Nebius about $0.72 (cap $1.00), Tavily about 72 est. (cap 300; about 170 with M15 to M17). Provider dashboards are authoritative |
