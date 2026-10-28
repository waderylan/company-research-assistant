# Worker latency experiment — October 27, 2026

Research latency improves, but the 1.5–2 second warm answer-TTFT reference remains unmet. The structured revenue lookup shows no consistent improvement.

## Runtime and method

Baseline: main source `3839576`, revision `csci599-a2-00018-xev`. Candidate: `perf/worker-latency`, revision `csci599-a2-00022-wis`, image digest `sha256:a99582a6ca3c08359fa94cba15c27d0804358efd8793483402433e927b64941d`. All 48 source/prompt files in the image match the working files byte for byte. The two overlay layers were downloaded and their digests checked independently of local Docker.

Both test revisions use API generation, the same routing policy, provider models, corpus and service settings. Public revision `csci599-a2-00016-geq` retains 100% traffic; it contains older application code than this baseline. These test results do not replace the [production measurements](../../../evaluation.md#latency).

Each workload runs once and then repeats three times on each target, alternating baseline/candidate order. Warm 1 is the second identical query, following the instructor's definition. The medians include all three repeats. TTFT ends at the first answer-text token; total time includes review and repair. Planner results and status events do not count as answer tokens. First requests are excluded from warm medians; no matched natural-idle cold test was performed.

## Timing results

All values are seconds. Each cell shows baseline → candidate.

| Query | Second identical query: TTFT / total | Warm median TTFT, n=3 | Warm median total, n=3 |
| --- | --- | --- | --- |
| AMD FY2025 amendment correction | 22.012 / 26.001 → 12.392 / 15.896 | 23.873 → 12.392 | 28.071 → 15.896 |
| Qualcomm FY2025 annual revenue | 5.852 / 8.100 → 3.577 / 6.463 | 5.852 → 6.556 | 8.100 → 8.491 |

Research's median TTFT falls about 48% and total time about 43%. The lookup's second repeat is faster, but its three-repeat median is slightly slower. Provider latency and model-selected tool steps vary; these samples do not establish population percentiles or isolate each optimization's contribution.

| Warm median | Initial RAG interval (s) | Total API rounds | Generation estimate (USD/query) |
| --- | --- | --- | --- |
| AMD, baseline → candidate | 7.359 → 0.253 | 6 → 5 | $0.01297586 → $0.00873355 |
| Qualcomm, baseline → candidate | Structured lookup | 6 → 7 | $0.00384807 → $0.00384223 |

The RAG interval includes initial retrieval, augmentation and delivery overhead. API rounds include planning, retries, workers and review.

## Implementation

- Research answers from sufficient initial evidence. Further lookups address gaps or exact quotation context.
- Bounded caches reuse query embeddings and scoped retrieval results. Keys preserve corpus, collection, query, filters and top-k; active-index validation still runs. Each answer is generated and reviewed for its question.
- Research-only requests use the original question for initial retrieval, avoiding cache misses from planner paraphrases. Mixed requests retain the specialist's assigned scope.
- `inspect_sources` reads up to four independent passages in one call. Failed batches do not partially update the source registry.
- Nebius streams the answer field inside the completion report, removing a separate generation round. NVIDIA bundles tool arguments, so its existing text-streaming round remains. Local Codex keeps its completion-then-prose protocol.
- A worker that omits its completion report gets one forced-tool retry with existing evidence. Unverified prose stays hidden; repeated omission remains a worker failure.

The [architecture](../../../architecture.md) defines cache bounds, streaming validation and recovery. No model or routing-policy change is included.

## Answer quality and verification

| Final candidate check | Result |
| --- | --- |
| AMD FY2025 revenue and current liabilities | $34.639B revenue; $9,455M liabilities at December 27, 2025, versus $7,281M at December 28, 2024. Checked against original filing evidence, including table units. |
| Intel FY2024/FY2025 risk comparison | Both years contain source-supported literal quotations. The final answer identifies revised disclosure of an existing exposure. Its explanation of skipped web checks is wrong; see below. |
| NVIDIA annual revenue and growth | $60.922B → $130.497B; increase $69.575B and 114.2034076%. Independent decimal replay matches registered C calculations and F input lineage. |
| Shared live MCP | Research and Current Developments both invoke `tavily_search` in different contexts. Both workers return answers; final status is partial because section separation and the requested two-sentence limits are unmet. |

The live case returns a dated, attributed third-party report. Tool execution and source provenance are verified; the underlying news event was not independently fact-checked. The earlier missing-completion failure remains in local evidence. Tests verify one corrective call and failure on repeated omission; the final live request no longer omits the news answer.

All **482 tests and four subtests pass**. Four real local Codex checks cover sparse filing facts, annual comparisons, paired quotations and explicit batch-tool invocation. The batch check returns AMD current liabilities of $7,281M and $9,455M with exact row quotations. Fixture, local-subscription and deployed results are distinct evidence.

Installed Chrome verifies visible answer growth, routing cards, timeline, citation inspection and Stop without page errors. All 27 source/artifact links return HTTP 200 on recheck after an earlier connection timeout. The actual Quant PNG separates USD billions and percentage growth into distinct panels; its CSV preserves C/F lineage and unscaled values.

## Usage

All development and final captures total **81 completed HTTP requests, 533 reported API rounds and $0.83928174 in generation estimates**, including failed/partial development results. The final 22-request comparison costs $0.20377427; its additional live request costs $0.02280747 and browser request $0.01209043. Two interrupted requests have unquantified usage. Local Codex checks use the subscription profile.

Nine uncached Tavily calls reserve an estimated **18 credits**, below the 100-credit review limit. These are token/credit estimates, not invoices or dashboard reconciliation. Hosting, builds, storage, egress and subscriptions are excluded. The [evidence record](WORKER_LATENCY_2026-10-27.json) retains per-query answers, cited evidence, API rounds, costs and verification summaries.

## Remaining limits

- The Intel answer says no post-filing check ran because “no further searches were available.” The request explicitly prohibits browsing. The filing comparison is supported, but this reason is misleading. Reproduce with the `paired-quotes` case in the benchmark; inspect `src/risk_summary.py`'s disabled-check context and `prompts/risk_summary.md`. One stochastic comparison does not establish when the defect began.
- The live compound query fails its formatting constraints. Reproduce the additional request retained in the evidence record. A partial status exposes the failure; it does not make the answer fully correct.
- A development run also fabricated a 53-week NVIDIA FY2024 period. That claim does not recur in the final calculation answer, but this branch adds no general fiscal-duration validator.
- Formal RAGAS is not rerun for this branch. Three source-reviewed quality cases and three warm repeats per workload do not establish general accuracy or latency guarantees. Review can still dominate total time: the final Intel comparison takes 44.519 seconds versus 35.866 on baseline.

## Reproduction

Build and deploy the baseline and candidate from their respective checkouts using the [README](../../../../README.md#container-image-and-cloud-run), with matching prepared data and settings. Then run:

```powershell
uv run --locked python scripts/compare_latency.py --baseline-url "https://latency-baseline---csci599-a2-s44x3gjlia-uw.a.run.app" --candidate-url "https://latency-candidate---csci599-a2-s44x3gjlia-uw.a.run.app" --output artifacts/latency-recheck.json
uv run --locked python deploy/browser_check.py --headless --base-url "https://latency-candidate---csci599-a2-s44x3gjlia-uw.a.run.app" --output-dir artifacts/latency-browser
```

The command makes 22 filings-only requests and preserves answers, SSE timing and usage. It refuses to overwrite existing output. Tag URLs can later move; the revision and image digest above identify this run. New raw output remains under ignored `artifacts/`.
