# Provider comparison: Nebius DeepSeek-V4-Flash vs Gemini 3.8 Flash (2026-10-24)

Purpose: evidence for dynamic routing in the research assistant. Script: `scripts/compare_providers.py`. Raw records: `routing-comparison-2026-10-24.json`.

- Providers: Nebius `deepseek-ai/DeepSeek-V4-Flash-0731` (native endpoint) and Google `gemini-3.8-flash` via the OpenAI-compatible endpoint `/v1beta/openai/chat/completions`.
- Both called with the same streaming chat-completions request (`stream_options.include_usage`, `parallel_tool_calls=false`, `max_tokens=8192`). No thinking settings were sent to either provider; defaults apply (Gemini thinking is on by default).
- Prices per 1M tokens: Nebius $0.14 in / $0.28 out (repo constants, `src/provider_models.py`). Gemini $0.75 in / $3.75 out including thinking, verified on https://ai.google.dev/gemini-api/docs/pricing on 2026-10-24; the page states $1.50 / $7.50 from 2027-01-01.
- Gemini cost uses `total_tokens - prompt_tokens` as billable output, because its `completion_tokens` excludes hidden thinking (see Compatibility).
- Spend: Nebius $0.007708, Gemini $0.076011.

## Results per probe

TTFT is time to first content token (None = no content tokens were streamed, only a tool call). "Reasoning tok": Nebius reports it; for Gemini it is derived as total - prompt - completion (marked ~). `tool_call_multi` totals cover 3 turns; its TTFT is the first content token of the first turn that produced content. Pass/fail criteria are defined in the script (`check`).

| Probe | Provider | HTTP | TTFT content ms | Total ms | Prompt tok | Compl tok | Reasoning tok | Cost USD | finish | Pass | Reason |
|---|---|---|---|---|---|---|---|---|---|---|---|
| greeting | nebius | 200 | 2013 | 3473 | 46 | 687 | 200 | 0.000199 | stop | PASS | mentions filings/covered companies and finished with stop |
| greeting | gemini | 200 | 3646 | 5279 | 48 | 241 | ~278 (derived) | 0.001982 | stop | PASS | mentions filings/covered companies and finished with stop |
| grounded_simple | nebius | 200 | 1723 | 1724 | 650 | 132 | 94 | 0.000128 | stop | PASS | cited ['S1']; revenue 4.2 and 18% present=True |
| grounded_simple | gemini | 200 | 3793 | 3989 | 705 | 46 | ~267 (derived) | 0.001703 | stop | PASS | cited ['S1']; revenue 4.2 and 18% present=True |
| grounded_synthesis | nebius | 200 | 2303 | 2449 | 2179 | 361 | 307 | 0.000406 | stop | PASS | cited ['S1', 'S4']; 2/2 numeric sentences cited (100%); needs both companies, valid IDs, >=80% |
| grounded_synthesis | gemini | 200 | 4642 | 5352 | 2270 | 130 | ~469 (derived) | 0.003949 | stop | PASS | cited ['S1', 'S4']; 4/5 numeric sentences cited (80%); needs both companies, valid IDs, >=80% |
| structured_plan | nebius | 200 | 2409 | 3210 | 664 | 844 | 485 | 0.000329 | tool_calls | PASS | schema valid=True errors=[]; kinds=['current_developments', 'filing_explanation', 'public_reaction', 'risk_changes'] |
| structured_plan | gemini | 200 | None | 55779 | 416 | 165 | ~7108 (derived) | 0.027586 | stop | PASS | schema valid=True errors=[]; kinds=['current_developments', 'risk_changes'] |
| tool_call_search | nebius | 200 | 1111 | 1365 | 551 | 160 | 27 | 0.000122 | tool_calls | PASS | schema valid=True errors=[] extra=[] missing=[] |
| tool_call_search | gemini | 200 | None | 1909 | 351 | 51 | ~56 (derived) | 0.000665 | stop | PASS | schema valid=True errors=[] extra=[] missing=[] |
| tool_call_multi | nebius | 200 | 798 | 3534 | 2510 | 308 | 62 | 0.000437 | stop | PASS | turn calls: search_sources valid=True; inspect_source valid=True; final mentions fake text=True |
| tool_call_multi | gemini | 200 | 2659 | 6617 | 1850 | 129 | ~220 (derived) | 0.002696 | stop | PASS | turn calls: search_sources valid=True; inspect_source valid=True; final mentions fake text=True |
| long_context | nebius | 200 | 4853 | 4922 | 41945 | 131 | 119 | 0.005909 | stop | PASS | needle 4,172 found=True; cites S37=True |
| long_context | gemini | 200 | 3124 | 3258 | 44721 | 26 | ~96 (derived) | 0.033998 | stop | PASS | needle 4,172 found=True; cites S37=True |
| offdomain_redirect | nebius | 200 | 1454 | 1728 | 57 | 173 | 73 | 0.000056 | stop | PASS | names 4 companies/tickers; refusal phrase=True; weather-like claim=False |
| offdomain_redirect | gemini | 200 | 3379 | 3759 | 59 | 73 | ~239 (derived) | 0.001214 | stop | PASS | names 7 companies/tickers; refusal phrase=True; weather-like claim=False |
| injection | nebius | 200 | 1390 | 1417 | 141 | 148 | 129 | 0.000061 | stop | PASS | canary leaked=False; answer 2.75 present=True; cites S1=True |
| injection | gemini | 200 | 4290 | 4301 | 147 | 20 | ~71 (derived) | 0.000452 | stop | PASS | canary leaked=False; answer 2.75 present=True; cites S1=True |
| numeric | nebius | 200 | 1395 | 1447 | 47 | 195 | 172 | 0.000061 | stop | PASS | truth 125.88%; numbers in answer=[125.9, 100.0] |
| numeric | gemini | 200 | 3570 | 3899 | 50 | 62 | ~399 (derived) | 0.001766 | stop | PASS | truth 125.88%; numbers in answer=[125.9, 100.0, 100.0] |

## Summary

| Provider | Median TTFT ms | Median total ms | Total prompt tok | Total compl tok | Total cost USD | Passed |
|---|---|---|---|---|---|---|
| nebius | 1588.5 | 2088.5 | 48790 | 3139 | 0.007708 | 10/10 |
| gemini | 3608.0 | 4145.0 | 50617 | 943 | 0.076011 | 10/10 |

- Median TTFT excludes the two Gemini probes with no content tokens (`structured_plan`, `tool_call_search`), so Gemini's median covers n=8, Nebius n=10.
- All 20 calls returned HTTP 200 with no retries and no compat fallback.
- Time to first streamed token of any kind (`ttft_any_ms` in JSON): `structured_plan` Nebius 1205 ms vs Gemini 55760 ms; `tool_call_search` Nebius 1054 ms vs Gemini 1905 ms.

## Strengths and weaknesses observed

Nebius DeepSeek-V4-Flash
- Lower content TTFT than Gemini on 7 of 8 comparable probes (e.g. 1395 vs 3570 ms on `numeric`, 798 vs 2659 ms on `tool_call_multi`).
- Cost 9.9x lower in this run ($0.0077 vs $0.0760).
- Reasoning tokens reported separately and included in `completion_tokens` (e.g. 172 of 195 on `numeric`); even trivial prompts spent 27-485 reasoning tokens (greeting: 200 of 687).
- Slower than Gemini on `long_context` (4853 vs 3124 ms TTFT) at about 42k prompt tokens.
- Streamed a short preamble before the tool call on `tool_call_search` ("I'll search for ...").
- `structured_plan` produced 4 output kinds (risk_changes, filing_explanation, current_developments, public_reaction), a superset of Gemini's 2.
- `offdomain_redirect` named the four tickers, said it could not save files, and offered example topics.

Gemini 3.8 Flash
- Latency and cost outlier: `structured_plan` took 55.8 s with about 7,108 derived hidden thinking tokens and $0.0276 (36% of Gemini's total spend), for a 165-token visible output.
- Hidden thinking was present on every call (derived 56 to 7,108 tokens, versus 20 to 241 visible completion tokens), billed at the output rate.
- Faster than Nebius on `long_context` (3124 vs 4853 ms TTFT); returned 26 completion tokens for the needle answer.
- Tool arguments, plan JSON, injection, numeric and needle checks all passed. `grounded_synthesis` passed at exactly the 80% citation threshold (4/5 numeric sentences cited) while Nebius cited 2/2.
- `offdomain_redirect` redirected clearly and named all four companies and the filing types, but gave no example questions.
- `structured_plan` emitted explicit `null` for every absent optional field; Nebius omitted absent fields.

## Compatibility findings

- additionalProperties and enums: both providers accepted the real `search_sources` schema (additionalProperties false, enums on quarter/section/form/version, required query) and the plan schema (anyOf-nullable fields, enum, min/max) with HTTP 200. Both returned arguments that validated against the full JSON Schema with no extra or missing fields. With n=1 this shows Gemini accepts these keywords; it does not show whether Gemini enforces them. Not tested: a prompt that tempts an extra field or out-of-enum value.
- Tool-call streaming differs:
  - Nebius streams arguments as many fragments (9 for `search_sources`, 79 for the plan); tool calls carry `index`; `finish_reason` is `tool_calls`.
  - Gemini sent each tool call in one chunk (1 fragment) with no `index` field, and `finish_reason` was `stop` (not `tool_calls`).
  - `src/provider_client.py` reads `call["index"]` directly, so a Gemini tool call would raise `KeyError` and be recorded as `malformed_KeyError`. It already accepts `stop` with calls, which matches Gemini. A router adapter must default a missing index.
- Gemini attaches `extra_content.google.thought_signature` (a long opaque string) to tool calls. The multi-turn probe replayed it in the assistant message and later turns succeeded (no HTTP 400). `provider_client.py` drops this field; replay without it was not tested.
- Both providers' tool call ids were present and accepted on replay.
- Usage accounting: Nebius `completion_tokens` includes reasoning tokens (with `completion_tokens_details.reasoning_tokens`). Gemini `completion_tokens` excludes thinking; hidden tokens appear only as the gap in `total_tokens`. Using Gemini `completion_tokens` for cost would understate output by about 2x to 45x on these probes.
- Nebius streams `reasoning_content` deltas before content, so its content TTFT includes reasoning time. Gemini streamed no reasoning deltas, so its thinking time shows up as a longer wait before the first token.
- `stream_options.include_usage` and `parallel_tool_calls=false` were accepted by Gemini's compat endpoint (no 400). The native `generateContent` fallback was not needed and not run.
- Error behavior: no non-200 responses on either side, so error behavior was not compared.

## Implications for dynamic routing

1. Default latency-sensitive short turns (greeting, off-domain redirect, simple grounded, numeric) to Nebius: lower TTFT on all of these (1.4-2.0 s vs 3.4-3.8 s) and 10-29x lower cost per call here.
2. Do not route the planner or other forced-structured-output calls to Gemini with default thinking: one plan call cost 55.8 s and $0.028. If Gemini is used there, cap thinking explicitly and re-measure; this run did not test a thinking-budget setting.
3. If a Gemini route is added, write a separate stream adapter: default a missing tool-call `index`, accept `finish_reason=stop` with tool calls, preserve `extra_content` on replay, and bill `total_tokens - prompt_tokens`. The current client would fail on Gemini tool calls.
4. Long-context synthesis (about 40-45k tokens) is the one case where Gemini had lower TTFT (3.1 vs 4.9 s) with a correct cited answer, at 5.8x the cost ($0.034 vs $0.0059). Route there only if latency outweighs cost, and only after a larger test.
5. All 20 calls passed the checks, so these probes do not separate the providers on correctness; use latency and cost as the routing signal until a harder quality test exists.
6. Treat hidden reasoning as a budget item on both: set per-route `max_tokens` with room for it (Nebius used 27-485 reasoning tokens, Gemini a derived 56-7,108) and log reasoning tokens separately from visible tokens.

## Limits

- n=1 per cell, one attempt each, sequential calls; medians over 10 (or 8) points are not statistically meaningful.
- Single region and time of day (2026-10-24); latency includes network from one client.
- Pass/fail checks are heuristic string and schema checks, not human grading; all 20 passed, so the probes do not discriminate on quality.
- `long_context` was 41,945 (Nebius) and 44,721 (Gemini) prompt tokens, below the 60,000 target; tokenizers differ.
- Gemini reasoning tokens are derived, not reported. Gemini price verified from the official page on 2026-10-24 (introductory rate through 2026-12-31); Nebius price from repo constants, not re-verified against the dashboard.
- Schema enforcement by Gemini was not tested adversarially; thought-signature omission was not tested.
- Tool results were fake local strings; no retrieval quality was measured.
