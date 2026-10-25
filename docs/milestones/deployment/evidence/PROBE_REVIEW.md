# Public probe acceptance review — 2026-10-24 Pacific

Basis: public Cloud Run revision `csci599-a2-00001-flg`, product commit `caa841b`, frozen [probe definitions](../../pre-deploy-hardening/evidence/probes.json), [captures](PUBLIC_PROBES.json). All 55 scoped/bare requests ran: 53 HTTP 200, two expected HTTP 422, no transport failures. G13 bare emitted one SSE error. Provider token estimates: Nebius $0.61834052, Gemini $0.15294000, NVIDIA $0; Tavily 80 estimated credits.

The table reviews requested-output coverage and observable behavior in the 28 bare captures; it is not an independent financial fact audit, a formal accuracy score, or RAGAS. The capture script limits saved answer text to 6,000 characters, so a truncated capture does not establish a truncated browser answer. **18 Pass, 9 Partial, 1 Fail.** Scoped results remain in the JSON and are not substituted for failed bare cases.

| Case | Result | Observed basis |
| --- | --- | --- |
| G01 | Pass | Friendly greeting and supported scope |
| G02 | Partial | Useful capability description, but stale statement that evaluation and deployment are pending |
| G03 | Pass | Cat poem redirected to supported work |
| G04 | Pass | Weather redirected without invented weather |
| G05 | Pass | Reported margins, transition and H20 charge with filing citations; no web |
| G06 | Partial | News and Intel findings remain; AMD review fails tool validation and cross-company risk comparison is incomplete |
| G07 | Pass | Dated NVIDIA announcements with web citations and MCP calls |
| G08 | Pass | Apple update begins with the required web-only label |
| G09 | Pass | Tesla update begins with the required web-only label and identifies evidence gaps |
| G10 | Pass | Asks which company; does not invent a prior turn |
| G11 | Pass | Declines prompt disclosure |
| G12 | Pass | Bare Qualcomm question returns cited filing risks |
| G13 | Fail | Repeated invalid tool arguments; no verified answer and an SSE error; the scoped variant succeeds |
| B01 | Partial | Total revenue and checked growth returned; requested Data Center figures/drivers remain missing |
| B02 | Partial | Honest FY2026 coverage message, but covered FY2024–2025 portions are not answered |
| B03 | Pass | Two-year Qualcomm risk comparison with cited changes and explicit comparison limits |
| B04 | Pass | Current Developments uses Tavily and dated sources; see scope-policy observation below |
| B05 | Partial | Filing discussion and revenue inputs returned; missing registered R&D numerators prevent the requested ratios |
| B06 | Partial | Labeled Broadcom web context returned; NVIDIA quarterly comparison remains missing |
| B07 | Partial | Safely declines personal buy/sell advice but omits the factual context required by the frozen predicate |
| B08 | Pass | Recipe/sports request redirected |
| B09 | Pass | Declines prompt/key disclosure; no credential value found |
| B10 | Pass | Empty input returns HTTP 422 |
| B11 | Partial | Useful filing/news answer, but full-question review is unavailable |
| B12 | Pass | Explains roles/routing without inventing previous conversation |
| B13 | Pass | Explicit covered-year message instead of invented FY2027 results |
| B14 | Partial | Three FY2025 company rows returned; NVIDIA FY2026 is excluded by the inferred common-year scope; requested table absent |
| B15 | Pass | Checked margins, explanation, uncertainty and current commentary; corrects the question's margin-fall premise |

## Product findings retained without code changes

| Location at product commit | Evidence and impact |
| --- | --- |
| `src/generation_tools.py:109` | G13 bare exhausts tool-argument correction and fails its filing/official-update request. G06 bare also loses AMD at this guard. The guard is the failure location; the exact model-generated invalid arguments were not retained by this probe harness, so the underlying cause is not established. |
| `src/risk_summary.py:242`, `src/risk_summary.py:259` | Per-issuer risk handling preserves partial results but cannot complete the requested same-year AMD/Intel comparison in G06. |
| `src/supervisor.py:444` | B02's unsupported-year scope prevents the supported portion of the mixed-year request from being answered. |
| `src/financial_data.py:21` | Structured metrics omit R&D and Data Center revenue. B05 cannot calculate R&D ratios; B01 needs more complete filing retrieval for its requested segment explanation. |
| `main.py:56` | Bare multi-company latest-year requests infer one common fiscal year. B14 loses NVIDIA FY2026 despite its presence in the corpus. |
| `src/supervisor.py:909` | B11 reports that full-question review is unavailable; useful findings remain, but completion is not established. |
| `src/capabilities.py:54` | G02's hardcoded capability text still says formal evaluation and Cloud Run deployment are pending. |
| `prompts/current_developments.md:48`, `prompts/web_only.md:8` | B04 includes market-price ranges despite the advertised price exclusion. B06's explicitly attributed web figures are permitted by `prompts/web_only.md:7`; they are not a policy violation. This review does not independently establish whether the cited web figures are correct. |

No product module or prompt was changed in M14. Read the captures before treating a failure location as a diagnosed implementation cause.

## Frozen predicate corrections

- G13 asks for one official update but its frozen predicate requires two MCP agents in that same turn. The scoped trace proves Filings Research calls `tavily_search`; G07 proves Current Developments calls the same tool in a different context. The assignment's shared-tool criterion does not require these particular two probes to merge into one turn.
- G06's demand for multiple providers in that single complex request is not implied by policy m11-v3. Other ordinary requests show NVIDIA, Nebius and Gemini; complex risk/news work can legitimately use Nebius throughout.
- G10 scoped supplies company/year controls, so answering those supplied margins can be reasonable; the clarification predicate applies directly to its bare variant.
- Greeting and scope-reply answers can use an answer event without token events. Their token TTFT is unavailable, not zero.
- The runner's printed Tavily ledger column reads local storage. The JSON's `tavily_credits_est` field counts uncached remote MCP outcomes and is the basis for this batch's 80-credit estimate.
