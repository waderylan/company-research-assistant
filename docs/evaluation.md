# Evaluation

<a id="grading-readiness-regression-2026-10-27-utc"></a>

## RAGAS metrics

RAGAS evaluates four [fixed filing questions](../tests/fixtures/ragas_heldout.json) using `gpt-6.1-sol` for generation and judging, with ONNX MiniLM embeddings. It covers static Filings Research over 46 documents and 11,764 chunks; web search is disabled. The deployed latency, cost and provider measurements below use API generation.

| Question | Faithfulness | Answer relevance | Context precision | Context recall |
| --- | ---: | ---: | ---: | ---: |
| AMD ZT Systems acquisition and manufacturing sale | 1.0000 | 0.8881 | 0.8567 | 1.0000 |
| Intel's conditional 14A development plan | 1.0000 | 0.6972 | 0.8783 | 1.0000 |
| NVIDIA indirect customers versus Qualcomm QTL licensees | 1.0000 | 0.8786 | 0.5182 | 1.0000 |
| NVIDIA FY2024 segments, revenue and Data Center classification | 1.0000 | 0.7142 | 0.9095 | 1.0000 |
| **Mean, n=4** | **1.0000** | **0.7945** | **0.7907** | **1.0000** |

Faithfulness measures support for answer statements; relevance measures question/answer similarity; precision measures relevant-passage ranking; recall measures support for reference facts. Reference answers stay outside generation. Scoring includes all model-visible retrieved and inspected passages, including uncited results and metadata.

All 16 values reproduce from recorded judgments and embeddings within `1e-6`, without model calls. [Results and judgments](milestones/deployment/evidence/CORRECTNESS_RAGAS_2026-10-27.json), [CSV](milestones/deployment/evidence/CORRECTNESS_RAGAS_2026-10-27.csv), [arithmetic replay](milestones/deployment/evidence/CORRECTNESS_RAGAS_VERIFY_2026-10-27.json), and the [reference erratum](../tests/fixtures/ragas_reference_errata.json) make the scores inspectable. These published questions are regression cases. Four cases and same-family judging limit generalization; faithfulness 1.0000 does not establish factual correctness or score every specialist.

<a id="cloud-run-deployment-2026-10-24"></a>

## Latency

These API measurements use Cloud Run revision `csci599-a2-00022-wis`. Eight measured requests cover AMD's FY2025 amendment and Qualcomm's FY2025 annual revenue. The [measurement record](milestones/deployment/evidence/BRANCH_EVALUATION_2026-10-28.json) contains requests, answers, API usage, source evidence and startup logs. [Deployment](milestones/deployment/README.md#deployment) identifies the current production revision and its smoke check.

| Request | Initial RAG + augmentation (s) | LLM API time (s) | Answer TTFT (s) | Total (s) |
| --- | ---: | ---: | ---: | ---: |
| AMD amendment — cold | 5.440 | 15.470 | 45.062 | 48.182 |
| AMD amendment — warm 1 | 0.462 | 10.902 | 8.855 | 11.946 |
| AMD amendment — warm 2 | 0.030 | 10.866 | 8.223 | 11.191 |
| AMD amendment — warm 3 | 0.015 | 11.220 | 8.486 | 11.472 |
| **AMD warm median, n=3** | **0.030** | **10.902** | **8.486** | **11.472** |
| Qualcomm revenue — first query | — | 8.595 | 7.512 | 9.879 |
| Qualcomm revenue — warm 1 | — | 6.235 | 3.577 | 6.463 |
| Qualcomm revenue — warm 2 | — | 8.701 | 6.556 | 8.935 |
| Qualcomm revenue — warm 3 | — | 8.243 | 6.714 | 8.491 |
| **Qualcomm warm median, n=3** | **—** | **8.243** | **6.556** | **8.491** |

**TTFT** runs from submission to the first streamed answer-text token. **Total** includes final coverage and claim review. Intermediate agent responses arrive sooner: the supervisor returns its plan at **3.553 s** in the second identical AMD query, before answer TTFT reaches **8.855 s**. Planner and tool events do not count as answer tokens.

Warm 1 is the second identical query, matching the instructor's definition. The cold AMD request follows a logged natural idle shutdown and new instance startup; engine initialization takes 20.385 s. Qualcomm's first query uses an initialized instance. Seven requests complete and one warm AMD answer remains partial after its amendment-quotation coverage check. All requests remain in the measurements.

The RAG column measures the SSE interval from initial retrieval to its evidence event, including augmentation and delivery overhead. Qualcomm uses structured observations. LLM time sums all reported planning, worker, repair and review calls, including network time. Stages do not sum to total because startup, tools and orchestration add time. One cold sample and three warm repeats per query do not establish population percentiles. Warm answer TTFT remains above the assignment's 1.5–2 s reference.

## Cost per query

Generation estimates sum `input tokens × input rate + billable output tokens × output rate` across planning, workers, retries and review.

| Request | Estimate (USD) |
| --- | ---: |
| AMD amendment — cold | $0.01574876 |
| AMD amendment — warm 1 | $0.00986430 |
| AMD amendment — warm 2 | $0.00731094 |
| AMD amendment — warm 3 | $0.00781329 |
| Qualcomm revenue — first query | $0.00383475 |
| Qualcomm revenue — warm 1 | $0.00319651 |
| Qualcomm revenue — warm 2 | $0.00384223 |
| Qualcomm revenue — warm 3 | $0.00386811 |
| **Total, eight requests** | **$0.05547889** |

All 46 API rounds report usage; Gemini billing includes hidden thinking. These are token estimates, not invoices. Hosting, storage, builds, secrets, egress and subscriptions are excluded. These eight filing-only requests use **zero Tavily credits**. NVIDIA developer access has a configured zero token price; access terms can change.

## Provider comparison

All three providers run in the same eight-request set. One API round is one model request. Rates are USD per million tokens used by the estimator.

| Provider / model | Observed role | API rounds | Median / maximum API time (s) | Estimate (USD) | Input / output rate |
| --- | --- | ---: | ---: | ---: | --- |
| NVIDIA / Nemotron Super | Financial Data | 14 | 0.639 / 0.947 | $0.00000000 | $0 / $0 developer access |
| Nebius / DeepSeek V4 Flash | Planning and Filings Research | 24 | 2.129 / 4.156 | $0.02856364 | $0.14 / $0.28 |
| Google / Gemini 3.8 Flash | Answer review | 8 | 1.890 / 2.526 | $0.02691525 | $0.75 / $3.75 through 2026-12-31 |

NVIDIA formats tool-supplied observations at the recorded zero token price. Nebius handles planning and evidence-heavy synthesis. Gemini provides independent small-input review; large reviews use cheaper Nebius. The [routing table](architecture.md#generation-routing) defines exact models, conditions and fallbacks. Different roles and inputs prevent a matched speed or accuracy ranking from these call times.

## Behavior checks and limits

The measurement record also includes deployed source checks: AMD revenue of $34.639B and current liabilities of $9,455M; literal Intel quotations from both requested years; and NVIDIA revenue of $60.922B and $130.497B with a checked increase of $69.575B and 114.2034%. Quant CSV and PNG outputs preserve input lineage and separate USD billions from percentages.

Installed Chrome verifies visible answer growth, routing cards, timeline, citation inspection and Stop without page errors. All 27 source/artifact links return HTTP 200 on recheck. Research and Current Developments both invoke shared `tavily_search` in different contexts. Link validity and model completion alone do not establish factual correctness.

The Intel answer incorrectly attributes a skipped web check to unavailable searches instead of the user's no-browsing instruction. The live compound answer remains partial because it combines sections and exceeds the requested sentence limits; its underlying news event is not independently fact-checked. These checks establish bounded behavior, not universal answer accuracy.

## Reproduction and verification

The [README](../COURSEWORK.md#static-filing-ragas) supplies setup and RAGAS commands. Saved scores replay without generation or judging:

```powershell
uv run --locked python scripts/verify_ragas_report.py docs/milestones/deployment/evidence/CORRECTNESS_RAGAS_2026-10-27.json --output artifacts/ragas/verification.json
$serviceUrl = (Get-Content -LiteralPath .cloud-run-url -Raw).Trim()
uv run --locked python deploy/browser_check.py --headless --base-url $serviceUrl --output-dir artifacts/browser-check
```

Request bodies in the measurement record reproduce the filing-only queries through `POST /api/chat`. Cold measurement requires a logged natural idle shutdown without HTTP keepalive polling; repeated identical queries measure warm behavior. New output belongs under ignored `artifacts/`.
