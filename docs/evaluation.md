# Evaluation

<a id="grading-readiness-regression-2026-10-27-utc"></a>

## RAGAS metrics

Static Filings Research was evaluated on four [fixed questions](../tests/fixtures/ragas_heldout.json) on October 27, 2026. It retrieves from 46 documents and 11,764 Chroma chunks. Generation and judging use local Codex `gpt-6.1-sol`, RAGAS 0.4.3, and ONNX MiniLM embeddings; web search is disabled.

| Question | Faithfulness | Answer relevance | Context precision | Context recall |
| --- | ---: | ---: | ---: | ---: |
| AMD ZT Systems acquisition and planned manufacturing sale | 1.0000 | 0.8881 | 0.8567 | 1.0000 |
| Intel's conditional 14A development plan | 1.0000 | 0.6972 | 0.8783 | 1.0000 |
| NVIDIA indirect customers versus Qualcomm QTL licensees | 1.0000 | 0.8786 | 0.5182 | 1.0000 |
| NVIDIA FY2024 segments, revenue, and Data Center classification | 1.0000 | 0.7142 | 0.9095 | 1.0000 |
| **Mean, four questions** | **1.0000** | **0.7945** | **0.7907** | **1.0000** |

Faithfulness measures support for generated statements. Answer relevance measures question/answer similarity. Context precision measures how well relevant passages rank; context recall measures retrieved support for reference facts.

Reference answers stay outside generation. Scoring includes all model-visible retrieved and inspected passages, including uncited results and source metadata. All 16 values reproduce from saved judgments and local embeddings within `1e-6`, without model calls. [Full results](milestones/deployment/evidence/CORRECTNESS_RAGAS_2026-10-27.json), [per-question CSV](milestones/deployment/evidence/CORRECTNESS_RAGAS_2026-10-27.csv), and [arithmetic replay](milestones/deployment/evidence/CORRECTNESS_RAGAS_VERIFY_2026-10-27.json) retain answers, contexts, and judgments. The [reference erratum](../tests/fixtures/ragas_reference_errata.json) records the source-backed segment clarification.

These are published regression questions, not an unseen test set. Four cases and same-family judging limit generalization. Faithfulness 1.0000 does not establish factual correctness or evaluate the other specialists and live web claims.

<a id="cloud-run-deployment-2026-10-24"></a>

## Latency

Five requests were measured against Cloud Run revision `csci599-a2-00016-geq` on October 27, 2026, using API models. The AMD question asks what its FY2025 10-K/A corrects; the Qualcomm question asks for FY2025 annual revenue. [Measurements](milestones/deployment/evidence/EVALUATION_CLOUD_RUN_2026-10-27.json) include requests, answers, source records, API timings, and startup logs.

| Request | Initial retrieval + augmentation (s) | LLM API time (s) | Answer TTFT (s) | Total request time (s) |
| --- | ---: | ---: | ---: | ---: |
| AMD amendment — cold | 4.206 | 10.598 | 29.477 | 32.084 |
| AMD amendment — warm 1 | 1.924 | 8.827 | 8.117 | 10.981 |
| AMD amendment — warm 2 | 1.781 | 12.996 | 12.409 | 15.639 |
| AMD amendment — warm 3 | 1.678 | 10.481 | 9.597 | 12.772 |
| **AMD matched warm median, n=3** | **1.781** | **10.481** | **9.597** | **12.772** |
| Qualcomm revenue — warm | — (structured lookup) | 19.462 | 17.990 | 20.661 |

**TTFT** runs from submission until the SSE client receives the first answer token; planner/tool traces do not count. **Total time** ends when the response stream completes, including answer review. **LLM API time** sums reported planner, worker, repair, and review rounds, including network time.

Intermediate agent responses arrive earlier: the planner returns its plan at about **1.9 seconds** in the second identical AMD query, before answer TTFT reaches **8.117 seconds**.

The retrieval column measures the SSE interval from `initial_retrieval` to its evidence event. It includes augmentation and delivery overhead; adaptive lookup time is not separately instrumented. These stages do not sum to total time, which also includes startup, tools, and orchestration.

The cold request follows a logged natural idle shutdown and new instance startup. Warm 1 is the second identical query, matching the instructor's warm-test definition: **8.117 s TTFT and 10.981 s total**. Warm 2 and 3 repeat it again with the engine initialized. The three-repeat median is **9.597 s TTFT and 12.772 s total**. One cold sample and three warm repeats do not establish population percentiles.

The separate [worker-latency experiment](milestones/deployment/evidence/WORKER_LATENCY_2026-10-27.md) compares a development branch with main on test-only revisions; public deployment measurements above remain unchanged.

## Cost per query

Generation cost is estimated for each API round as `input tokens × input rate + billable output tokens × output rate`, then summed across planning, workers, retries, and review.

| Request | Generation estimate (USD) |
| --- | ---: |
| AMD amendment — cold | $0.00902781 |
| AMD amendment — warm 1 | $0.00769676 |
| AMD amendment — warm 2 | $0.01622311 |
| AMD amendment — warm 3 | $0.00950161 |
| Qualcomm revenue — warm | $0.00305963 |
| **Total, five requests** | **$0.04550892** |

All 26 API rounds report usage. Gemini output accounting includes billable thinking. These are token estimates, not invoices; Cloud Run, storage, builds, secrets, egress, and subscription fees are excluded. No Tavily calls occur: **zero credits**. NVIDIA's configured developer-access price is zero; future access terms may change.

## Provider comparison

All three providers run in the same five-request Cloud Run pass. One API round is one model request, not a complete user query. Prices are USD per million tokens, as used on October 27, 2026.

| Provider / model | Observed role | API rounds | Median / maximum API time (s) | Total estimate (USD) | Input / output rate |
| --- | --- | ---: | ---: | ---: | --- |
| NVIDIA / Nemotron Super | Financial Data | 3 | 0.757 / 13.942 | $0.00000000 | $0 / $0 developer access |
| Nebius / DeepSeek V4 Flash | Planning and Filings Research | 18 | 1.906 / 2.958 | $0.02377242 | $0.14 / $0.28 |
| Google / Gemini 3.8 Flash | Answer review | 5 | 2.235 / 2.358 | $0.02173650 | $0.75 / $3.75 through 2026-12-31 |

NVIDIA formats tool-supplied financial observations at the recorded zero token price. Nebius handles structured planning and filing synthesis. Gemini supplies an independent review; the production router sends large reviews to cheaper Nebius. [Production routing](architecture.md#generation-routing) gives exact model IDs, selection conditions, and fallbacks.

These providers perform different roles with different inputs, so their median call times are not a matched speed or accuracy ranking. The pass demonstrates actual provider use, cost, and latency; successful completion and valid citations alone do not prove answer correctness.

## Reproduction and verification

[README commands](../README.md#static-filing-ragas) run fresh capture and scoring. Saved scores can be checked without generation or judge calls:

```powershell
uv run --locked python scripts/verify_ragas_report.py docs/milestones/deployment/evidence/CORRECTNESS_RAGAS_2026-10-27.json --output artifacts/ragas/verification.json
```
