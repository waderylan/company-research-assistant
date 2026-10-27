# Evaluation

This report separates static Filings Research RAGAS, hosted provider comparisons, full-application checks, and public Cloud Run measurements. The newest static cohort is the local subscription correctness regression below. Earlier local and deployed runs retain their original runtime/index versions and question sets. Scores measure their stated cohort, not universal answer accuracy.

## Quotation and filed-fact regression (2026-10-27 UTC)

The [correctness checks](milestones/deployment/evidence/CORRECTNESS_2026-10-27.md)
verify source-scoped quotation coverage and literal table-label navigation. The
suite passes 463 tests plus four subtests. Final API-profile generation returns
both Intel risk quotations; installed Chrome returns AMD revenue and current
liabilities of $9,455 million with working source inspection. Broader development
probes cover a second issuer's risk comparison and other balance-sheet rows/years.

Four published static Research questions are captured and scored again on a frozen
runtime using Codex `gpt-6.1-sol`, RAGAS 0.4.3 and the pinned ONNX embeddings, with
web disabled. All 16 values are present and independently replayed from 73 saved
judgments. [Report](milestones/deployment/evidence/CORRECTNESS_RAGAS_2026-10-27.json),
[per-question CSV](milestones/deployment/evidence/CORRECTNESS_RAGAS_2026-10-27.csv),
[replay](milestones/deployment/evidence/CORRECTNESS_RAGAS_VERIFY_2026-10-27.json).

| n | Faithfulness | Answer relevance | Context precision | Context recall |
| ---: | ---: | ---: | ---: | ---: |
| 4 per metric | 1.0000 | 0.7945 | 0.7907 | 1.0000 |

Median retrieval/model-wait/answer-TTFT/total times are 5.183/15.588/15.041/21.923
seconds, with 49 model-visible contexts. Concurrent local work affects these
descriptive timings; they are not Cloud Run cold/warm measurements. The questions
are regression cases and use same-family judging. Small stochastic differences
from earlier cohorts do not establish a causal quality improvement. Static Research
scores do not measure every worker, reviewer or live claim.

The three API-profile verification attempts use $0.08116386 in known generation
estimates, including the retained preliminary partial answer. The final Intel
quotation request takes 45.092 seconds and costs $0.03244855 across its reported
model rounds. There are zero Tavily calls. Subscription usage and allocated fees,
unreported failed usage and platform costs are unavailable. The corpus fingerprint
remains `970284235e0d647542d02ddd1327fd964a74ccb2b39b7a4f8b7dbaa92fda4176`.

## Grading-readiness Cloud Run acceptance (2026-10-27 UTC)

[Release evidence](milestones/deployment/evidence/GRADING_READINESS_RELEASE_2026-10-27.md) identifies runtime source `91d9618` and serving revision `csci599-a2-00016-geq` at 100% traffic. Fourteen staged requests produce 11 completed, two partial and one expected coverage gap; fresh public API and browser requests complete after promotion. A separate browser request verifies Stop. All 50 inspection/download URLs and overlapping AMD/Intel isolation pass. Chrome records 75 actual token events, citation/model/timeline inspection and desktop/phone layout without page errors.

A10 fails the requested before/after quotation acceptance because review removes the after-quote. A3 has both correct Q4 calculations but remains partial for an unverified Data summary. A16 executes all five specialists and preserves checked growth, while retaining unnecessary unavailable FY2024-growth commentary. These limitations remain visible; no validators are relaxed. Known generation estimates are $0.18525727; seven uncached Tavily calls are about 14 credits under the existing estimate. Unreported canceled/failed usage and platform/Tavily charges are excluded. This bounded pass is separate from static RAGAS and provides no new natural-idle cold or independent-project measurement.

## Grading-readiness regression (2026-10-27 UTC)

Four published held-out questions are now regression cases, not unseen evaluation. The candidate uses local Codex `gpt-6.1-sol` generation/judging and pinned ONNX embeddings, with web disabled. Faithfulness **1.0000**, answer relevance **0.8228**, context precision **0.8100**, and context recall **1.0000** are unweighted means over four values each. All 16 values independently replay from saved judgments. One capacity-failed precision metric is retried without replacing any available number; its [initial failure and retry](milestones/deployment/evidence/GRADING_READINESS_RAGAS_RETRY.json) remain recorded. The [report](milestones/deployment/evidence/GRADING_READINESS_RAGAS_2026-10-27.json), [per-question CSV](milestones/deployment/evidence/GRADING_READINESS_RAGAS_2026-10-27.csv), and [arithmetic verification](milestones/deployment/evidence/GRADING_READINESS_RAGAS_VERIFY.json) preserve identities and judgments.

Median retrieval is 2.0335 s, model wait excluding tools 16.9385 s, answer TTFT 12.119 s, and total 18.971 s. There are 48 model-visible contexts. No hosted generation, Tavily, or judge API charge occurs in this cohort; subscription token usage and its allocated cost are unavailable. Small samples, published questions, and same-family judging limit the result. It covers static Research only, not supervisor correctness, news accuracy, or the candidate's Cloud Run behavior.

Capture metadata records the pre-commit Git base plus exact working-source hashes; later UI/chart, metadata and archive changes do not retroactively become this measured runtime. The corpus fingerprint stays `970284235e0d647542d02ddd1327fd964a74ccb2b39b7a4f8b7dbaa92fda4176`. The [release-preparation report](milestones/deployment/evidence/GRADING_READINESS.md) separates these captures from local full-application and browser checks. Existing cold/warm Cloud Run measurements below remain historical; the later deployment acceptance is recorded separately above.

| Query / runtime | Actual providers | Input / billed output tokens | Generation estimate | Retrieval / model wait | Answer TTFT / total | Status |
| --- | --- | --- | --- | --- | --- | --- |
| A15 official update plus news; local app, hosted API profile | Nebius, NVIDIA, Google | 139,233 / 2,935 | $0.02406041, including planner, worker rounds and both reviews | Unavailable separately | 42.567 / 53.689 s | Partial: official search returns no sources; distinct shared MCP calls verified. |
| Static Research regression; local Codex, four requests | OpenAI subscription | Unavailable | No hosted API charge; subscription allocation unavailable | Median 2.0335 / 16.9385 s | Median 12.119 / 18.971 s | Four static captures with all metrics available. |

[Attempt records](milestones/deployment/evidence/GRADING_READINESS_CASES.json) retain actual serving IDs, token use, costs, questions and statuses. A15 and the retained browser request total $0.02722344 in known generation estimates; unreported canceled/earlier browser usage and Tavily/platform charges are excluded. The matched provider-comparison table below remains a separate historical population.

## Reliability follow-up (2026-10-25)

The [release report](milestones/deployment/evidence/RELIABILITY_2026-10-25.md) records the tool/citation recovery changes, restored NVIDIA MD&A boundaries, rebuilt index, and bounded application checks. Its held-out static RAGAS cohort uses the same four questions and source-reviewed references with hosted generation and a local subscription judge. All 16 metric values reproduce from saved judgments; no failed value is replaced with zero. The scores below are a new candidate cohort, separate from the earlier deployed evaluation. The report retains the Intel recall/faithfulness gaps, terminology-case retrieval noise, exact runtime hashes, and version limits.

Full application checks use the five-specialist supervisor and live web tools. Direct static Research timings and RAGAS scores do not measure those complete workflows or cold-start behavior.

## Static RAGAS results

The four required metrics use the actual `ragas.metrics.collections` implementations in **RAGAS 0.4.3**. Values below are unweighted means of per-question scores; unavailable scores are never replaced with zero. The fixed sets contain **12 unique answerable questions**: eight development and four held-out. Each repeated cohort retains its own captured answers, source contexts, judgments, and runtime identity.

| Cohort | n per metric | Faithfulness | Answer relevance | Context precision | Context recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development baseline | 8 | 0.9792 | 0.8070 | 0.6654 | 0.9583 |
| Development refined | 8 | 0.9821 | 0.7969 | 0.7430 | 1.0000 |
| Native held-out | 4 | 1.0000 | 0.8060 | 0.8169 | 0.9375 |
| Hosted held-out, earlier run (2026-10-22) | 4 | 1.0000 | 0.8353 | 0.8025 | 1.0000 |
| Hosted held-out, m11-v3 rerun (2026-10-24) | 4 | 0.9038 | 0.7508 | 0.8439 | 0.9500 |
| **Hosted held-out, reliability follow-up (2026-10-25)** | 4 | 0.9396 | 0.8007 | 0.8069 | 0.8750 |

The [full report](milestones/experience-evaluation/evidence/RAGAS_2026-10-22.json) records unrounded values, each answer, source identities, every structured judgment, model versions, runtime hashes, valid/missing counts, dispersion and timings. The [CSV](milestones/experience-evaluation/evidence/SCORES_2026-10-22.csv) gives all 24 rows at full numeric precision. Values printed as 1.0000 can be slightly below one because context precision uses RAGAS' denominator epsilon.

Development context precision rises **0.0777** (7.77 percentage points), with six cases improving, one unchanged and one declining. Recall rises **0.0417**, from one improved case and seven unchanged. Relevance falls **0.0101**. Faithfulness rises only **0.0030**; the changed decomposition of a procedural sentence explains that difference, so it is not evidence of improved financial accuracy. One stochastic before/after pair per question does not identify a causal effect.

| Development case | Faithfulness, before → after | Relevance | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| ragas_dev_01 | 1.0000 → 1.0000 | 0.8161 → 0.7842 | 0.5516 → 0.6429 | 1.0000 → 1.0000 |
| ragas_dev_02 | 1.0000 → 1.0000 | 0.8267 → 0.8366 | 0.2283 → 0.3894 | 1.0000 → 1.0000 |
| ragas_dev_03 | 1.0000 → 1.0000 | 0.6921 → 0.7084 | 1.0000 → 1.0000 | 1.0000 → 1.0000 |
| ragas_dev_04 | 1.0000 → 1.0000 | 0.8564 → 0.8564 | 0.9889 → 0.9403 | 0.6667 → 1.0000 |
| ragas_dev_05 | 0.8333 → 0.8571 | 0.7305 → 0.7267 | 0.3076 → 0.4125 | 1.0000 → 1.0000 |
| ragas_dev_06 | 1.0000 → 1.0000 | 0.8734 → 0.8441 | 0.6152 → 0.8529 | 1.0000 → 1.0000 |
| ragas_dev_07 | 1.0000 → 1.0000 | 0.7745 → 0.7154 | 0.7762 → 0.8298 | 1.0000 → 1.0000 |
| ragas_dev_08 | 1.0000 → 1.0000 | 0.8864 → 0.9037 | 0.8552 → 0.8767 | 1.0000 → 1.0000 |

Case questions, source excerpts and atomic reference facts are in the [development fixture](../tests/fixtures/ragas_development.json). Cases cover AMD's amendment, NVIDIA annual margins, Intel's Altera accounting, Qualcomm deferred taxes, AMD Q2 margins, NVIDIA Q2 Blackwell timing, cross-company manufacturing and QTL recognition/growth.

| Held-out case | Faithfulness, Codex / Hosted | Relevance | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| ragas_holdout_01 | 1.0000 / 1.0000 | 0.8292 / 0.8869 | 1.0000 / 1.0000 | 1.0000 / 1.0000 |
| ragas_holdout_02 | 1.0000 / 1.0000 | 0.7080 / 0.7583 | 0.7261 / 0.7155 | 1.0000 / 1.0000 |
| ragas_holdout_03 | 1.0000 / 1.0000 | 0.8941 / 0.8755 | 0.5414 / 0.4943 | 0.7500 / 1.0000 |
| ragas_holdout_04 | 1.0000 / 1.0000 | 0.7927 / 0.8205 | 1.0000 / 1.0000 | 1.0000 / 1.0000 |

The [published held-out fixture](../tests/fixtures/ragas_heldout.json) covers AMD acquisition/disposition timing, Intel's conditional 14A plan, NVIDIA/Qualcomm customer definitions and NVIDIA segment reporting. It was withheld from implementation decisions until all four native captures completed. These questions are now public regression cases; future tuning on them needs a new held-out set.

## Hosted RAGAS rerun with policy m11-v3 (2026-10-24)

The four hosted held-out questions were captured again with `--profile api` and scored by the unchanged procedure: same [held-out fixture](../tests/fixtures/ragas_heldout.json), [reference errata](../tests/fixtures/ragas_reference_errata.json), RAGAS 0.4.3 metrics, Codex subscription judge and local ONNX embeddings. No prompt, fixture or judge was changed to move a number. Routing policy `m11-v3` served the 22 generation rounds: 19 on NVIDIA `nvidia/nemotron-3.5-super-vl-120b-a12b` (direct Research and Financial Data rows) and 3 on Nebius `deepseek-ai/DeepSeek-V4-Flash-0731` (multi-scope rows). This direct-worker path has no answer review, so Gemini is not exercised here. The product code differs from the 2026-10-22 freeze (planner scope handling and routing), so the earlier freeze record does not apply to this run. The independent source review was not repeated.

| Cohort | n per metric | Faithfulness | Answer relevance | Context precision | Context recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hosted held-out, earlier run (2026-10-22) | 4 | 1.0000 | 0.8353 | 0.8025 | 1.0000 |
| Hosted held-out, m11-v3 rerun (2026-10-24) | 4 | 0.9038 | 0.7508 | 0.8439 | 0.9500 |

| Held-out case | Faithfulness, earlier / rerun | Relevance | Precision | Recall |
| --- | ---: | ---: | ---: | ---: |
| ragas_holdout_01 | 1.0000 / 0.9167 | 0.8869 / 0.7868 | 1.0000 / 1.0000 | 1.0000 / 1.0000 |
| ragas_holdout_02 | 1.0000 / 1.0000 | 0.7583 / 0.6592 | 0.7155 / 0.8736 | 1.0000 / 1.0000 |
| ragas_holdout_03 | 1.0000 / 0.9091 | 0.8755 / 0.8738 | 0.4943 / 0.5019 | 1.0000 / 1.0000 |
| ragas_holdout_04 | 1.0000 / 0.7895 | 0.8205 / 0.6835 | 1.0000 / 1.0000 | 1.0000 / 0.8000 |

The rerun scores lower on faithfulness (−0.0962), answer relevance (−0.0845) and context recall (−0.0500) and higher on context precision (+0.0414). With n=4 and one generation per question these differences are not statistically meaningful; model sampling alone can move them, and the judge rates the same four questions with new answers. All 16 metric values are present; none is replaced with zero. The four rerun question-runs cost an estimated $0.0036 in total (about $0.0009 each) in token-based hosted estimates, against $0.0021 each in the earlier run. The [full report](milestones/pre-deploy-hardening/evidence/RAGAS_2026-10-24.json), [CSV](milestones/pre-deploy-hardening/evidence/SCORES_2026-10-24.csv) and [arithmetic replay](milestones/pre-deploy-hardening/evidence/RAGAS_VERIFY_2026-10-24.json) (16 values recomputed, zero model calls) hold the answers, judgments and timings.

## Provider comparison and per-query cost (2026-10-24)

The tables below retain their historical source/runtime identities. They are not measurements of the grading-readiness candidate. Generation cost sums every reported planner, worker, review, retry and fallback attempt: input tokens times input rate plus billable output tokens times output rate. Missing usage remains unknown; Gemini billable output includes hidden thinking. NVIDIA's recorded zero token charge describes that developer access, not guaranteed future terms. Tavily credits, subscription fees, local compute and Cloud Run/platform charges remain separate.

| Serving provider / exact model | Workload / n | Latency and answer TTFT | Token estimate at recorded 2026-10-24 rates | Quality check and limits |
| --- | --- | --- | --- | --- |
| Nebius / `deepseek-ai/DeepSeek-V4-Flash-0731` | Matched controlled probes, 10 | Median total 2.0885 s; content TTFT 1.5885 s | $0.007708 total; $0.14/M input, $0.28/M output | 10/10 heuristic checks; one run per cell, not a factual-accuracy study. |
| Google / `gemini-3.8-flash` | Same matched probes, 10 | Median total 4.1450 s; content TTFT 3.6080 s over eight content-emitting cells | $0.076011 total; $0.75/M input, $3.75/M billable output | 10/10 heuristic checks; thinking included; introductory rates through 2026-12-31. |
| NVIDIA / `nvidia/nemotron-3.5-super-vl-120b-a12b` | Narrow production-role calls, 39 | Median call 1.5 s; separate answer TTFT unavailable | Recorded token charge $0 | Dissimilar roles/inputs prevent matched speed or quality comparison with the rows above. |

Matched records: [controlled comparison](research/routing-comparison-2026-10-24.md). NVIDIA call population: [final local-container probes](milestones/pre-deploy-hardening/evidence/final.json). The production-role aggregates below are a separate population.

| Workload / runtime and cohort | Providers | Input/output tokens | Generation cost | Retrieval / model wait / answer TTFT / total seconds | Status |
| --- | --- | --- | --- | --- | --- |
| Direct static Research, deployed development (8), source `caa841b` | NVIDIA and Nebius workers | Per-attempt records in [capture](milestones/deployment/evidence/RAGAS_DEPLOYED.md); not aggregated here | $0.01781052 cohort; $0.00222632/request | Medians 0.954 / 7.495 / 7.136 / 8.837 | Eight captured; static worker only. |
| Direct static Research, deployed published held-out (4), same source | NVIDIA and Nebius workers | Same capture's per-attempt records | $0.00373198 cohort; $0.00093300/request | Medians 0.889 / 3.928 / 3.250 / 4.614 | Four captured; recall gaps retained. |
| Matched warm full requests (3), original Cloud Run cohort | Planner, workers and reviews; see [measurements](milestones/deployment/evidence/MEASUREMENTS.json) | Attempt records retain known usage; unavailable fields stay unknown | $0.00808521/request mean | Retrieval/model wait unavailable separately; TTFT 19.0192 median / total 22.6053 median | Cited answers; n=3, not a benchmark. |

Detailed per-query and per-attempt rows in linked JSON/CSV records retain token counts and timing; total time cannot be substituted for retrieval or model wait. The cold/warm table below separates one observed natural-idle cold request from warm service. No new cold sample or second-project deployment is inferred from these records.

**Nebius against Gemini.** The [comparison note](research/routing-comparison-2026-10-24.md) ran ten identical streaming probes on each provider (one run per cell, one client and region): Nebius DeepSeek-V4-Flash had median time to first content token 1,588.5 ms and median total 2,088.5 ms at $0.0077 total; Gemini 3.8 Flash had 3,608.0 ms and 4,145.0 ms at $0.0760 total (hidden thinking billed as output). Both passed 10 of 10 heuristic checks, so the probes do not separate quality. The planner probe took 55.8 s on Gemini against 3.2 s on Nebius, and a 42,000-token context reached the first token in 3.1 s on Gemini against 4.9 s on Nebius at 5.8 times the cost. These measurements set the m11-v3 rows in [M11](milestones/provider-routing/README.md#models-and-routing).

**Per-provider calls in the final run** (medians and counts computed over the records in final.json; local container, [final.json](milestones/pre-deploy-hardening/evidence/final.json) `calls`):

| Provider | Role | Calls | Median call latency | Median input tokens | Estimated cost |
| --- | --- | ---: | ---: | ---: | --- |
| Nebius DeepSeek V4 Flash | planner, multi-scope workers, large reviews | 116 | 3.2 s | 6,318 | $0.2197 ($0.0019 per call) |
| NVIDIA Nemotron Super | direct filing and number lookups | 39 | 1.5 s | 6,831 | $0 (free developer endpoint) |
| Gemini 3.8 Flash | small answer reviews | 12 | 2.3 s | 6,233 | $0.0583 ($0.0049 per call) |

**Timing of the hosted rerun** ([CSV](milestones/pre-deploy-hardening/evidence/SCORES_2026-10-24.csv), four questions, local, one at a time): total 10.6–12.9 s (median 12.0 s), retrieval 0.14–0.43 s (median 0.19 s), model wait excluding tools 10.4–12.7 s (median 11.7 s), time to first answer token 7.2–11.0 s (median 9.7 s).

**Final probe run (local container, hosted routing, not Cloud Run).** Of 41 requests sent (two planned probes were skipped by the Tavily credit guard), 39 returned HTTP 200 with answers and 2 returned the expected HTTP 422 for the empty question ([final.json](milestones/pre-deploy-hardening/evidence/final.json), [summary](milestones/pre-deploy-hardening/evidence/SUMMARY.md)). Estimated token-based cost per request: median $0.0007 (greetings and replies that run no worker cost under $0.001), maximum $0.0644 (a four-section risk comparison); total time median 3.9 s, maximum 100.9 s. The 16 requests that streamed an answer after tool rounds had time to first token median 23.7 s (range 2.2–96.3 s), because workers retrieve and call tools before the answer text streams. Per-call model latency (`request_seconds`) and cost are in each record. The 16 answer reviews are summarized in the [M15 report](milestones/pre-deploy-hardening/evidence/FINAL_REPORT.md#6-gemini-reviewer-decision): 12 on Gemini (median 2.3 s, $0.0049 each) and 4 on Nebius for inputs over the 15,000-token cap (median 13.0 s, $0.0062 each). Estimated costs are not invoices. The six probes skipped here ran afterwards, and the probes the fixes affect were rerun; the latest counts (22 PASS, 6 PARTIAL, 0 FAIL of 28 bare) and the classification of each remaining PARTIAL are in the [probe summary](milestones/pre-deploy-hardening/evidence/SUMMARY.md).

**Deployed results:** [Cloud Run measurements](#cloud-run-deployment-2026-10-24) below distinguish public cold/warm serving from the earlier local numbers above.

## Dataset and run boundaries

- An independent coding agent authors eight development questions, four sealed held-out questions and two separate controls. References contain 44 atomic facts across the 12 metric questions, backed by 24 exact spans from 12 immutable documents. Full-document and excerpt hashes plus Unicode character offsets are checked against the prepared corpus. The actual retriever still searches the 46-document, 11,764-chunk corpus within selected scope. [Dataset audit](milestones/experience-evaluation/evidence/DATASET_AUDIT_2026-10-22.json).
- Baseline product code is the frozen product recorded in the [freeze record](milestones/experience-evaluation/evidence/FREEZE_2026-10-22.json); M12's automatic Risk web integration is excluded. Development feedback changes general source scoping, not ticker-specific answers. The final product/prompt hashes stay unchanged through native and hosted held-out captures and match the [freeze record](milestones/experience-evaluation/evidence/FREEZE_2026-10-22.json).
- Each run invokes the real `research_turn` worker: initial Chroma retrieval, LCEL augmentation, model-driven search/inspection, completion reporting and citation verification. This is not the whole supervisor/browser workflow. Selected company/year and question enter generation; reference answers, expected facts and reference passages do not. No live-check state is supplied, no web tool is exposed and no Tavily calls occur.
- Contexts include **all** unique model-visible chunks, including uncited results, in first-seen adaptive retrieval order. Inspection widens that chunk's context without adding a duplicate rank. Actual observed metadata, including filing form/version and period end, accompanies text. Post-generation citation checks do not add model-visible evidence. Precision therefore measures the adaptive accumulated ordering, not one fixed top-k query.
- Development and native held-out generation use the local Codex subscription, `gpt-6.1-sol`. Judge generation uses the same model family through a custom `InstructorBaseRagasLLM` adapter. This creates possible self-judging bias. The independent reviewer is another coding agent, not a human adjudicator, and can see the run type. No statistical population-accuracy or blinded human-study claim is made.
- Embeddings use the pinned CPU ONNX `all-MiniLM-L6-v2`, 384 dimensions, with model artifact hash in the report. Python is 3.13.12; RAGAS 0.4.3, Chroma 1.5.9, ONNX Runtime 1.31.0, LangChain Core 1.6.10 and Pydantic 2.14.1 are recorded. `langchain-community==0.4.1` is pinned for evaluation because 0.4.2 removes a module imported by this RAGAS release. RAGAS stays in the development dependency group.

## Metric definitions and calibration

- **Faithfulness:** supported generated statements divided by all generated statements. The unmodified RAGAS judge first decomposes the answer, then checks those statements against contexts. [RAGAS faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/).
- **Answer relevance:** mean cosine similarity between the original question and three independently generated questions inferred from the answer. Pinned collection behavior returns zero when all generated responses are noncommittal. It does not establish factual correctness. [RAGAS response relevancy](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/answer_relevance/).
- **Context precision:** average precision of reference-relevant chunks in their observed order, using RAGAS' binary verdicts and epsilon. It is not simply the fraction of relevant chunks. [RAGAS context precision](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_precision/).
- **Context recall:** reference statements supported by retrieved contexts divided by all decomposed reference statements. It measures retrieved support, not whether the answer actually states every required fact. [RAGAS context recall](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/).

[Calibration](milestones/experience-evaluation/evidence/CALIBRATION_2026-10-22.json) uses a separate synthetic company example. The supported answer scores faithfulness/precision/recall 1; a numerically contradicted answer scores faithfulness 0 while relevance remains 0.9566. An irrelevant answer has relevance 0.1659. With reference support removed, precision/recall are 0 even though answer relevance stays 0.9571. These controls validate basic directionality, not domain-wide judge accuracy. Their four rows are excluded from corpus metric averages.

Each relevancy draw has a separate cache sample index. Cache identity includes model, schema, prompt, transport hash and draw index. Identical previously judged inputs can replay; different inputs are not substituted. The selected scoring runs record 393 judge invocations: 240 new calls and 153 cache hits. Those counts exclude other calibration/preliminary work and are not session token totals. No paid judge or embedding fallback exists.

## Evaluation corrections and interpretation limits

The [method correction record](milestones/experience-evaluation/evidence/METHOD_CORRECTIONS_2026-10-22.json) and [preserved preliminary evidence](milestones/experience-evaluation/evidence/PRELIMINARY_2026-10-22.json) retain development failures:

1. Initial cache design replayed one answer-relevance question for all three draws. Separate draw identities fix this; a regression checks three actual calls followed by exact three-draw replay. Calibration v2 and final scores use the corrected adapter.
2. Initial metric context export omitted metadata observed by the answering model. A supported fiscal-year-end statement was consequently rejected. The corrected `metadata-v2` protocol includes actual source metadata for every cohort. Preliminary text-only scores are not mixed into the headline table.
3. An independent post-capture source audit finds an overbroad reference clause about NVIDIA's Data Center market. An explicit [reference erratum](../tests/fixtures/ragas_reference_errata.json) narrows it to the accelerated-computing platform and two reportable segments. Original fixture bytes, questions, captures and prior scores remain preserved. Original/corrected reference hashes are recorded; reference-based metrics are rerun. Native case04 numeric scores do not change. Hosted answers are evaluated with the corrected reference.

[Arithmetic replay](milestones/experience-evaluation/evidence/ARITHMETIC_2026-10-22.json) recomputes **all 96 values** from saved structured judgments and local embeddings with zero new model calls, within 1e-6. It retains the three relevance cosine values, binary precision verdicts, recall counts and rejected faithfulness statements.

Faithfulness rejects the development AMD sentence saying no adjusted margin was calculated, because the filing cannot establish what the answer did. The five financial statements in the baseline case pass; the procedural statement gives 5/6 = 0.8333. The refined decomposition gives 6/7 = 0.8571. These raw scores remain unchanged. The metadata correction separately clears the supported AMD fiscal-end rejection in the manufacturing case.

## Independent source review

This section covers the 2026-10-22 runs; the 2026-10-24 rerun answers were not reviewed.

| Capture | Useful answers | Fully stated reference facts | Supported / unsupported reviewed claims | Verified returned contexts |
| --- | ---: | ---: | ---: | ---: |
| Development baseline | 8/8 | 24/28; four partial details | 90 / 0 | 96/96 |
| Development refined | 8/8 | 28/28 | 93 / 0 | 80/80 |
| Native held-out | 4/4 | 15/16; one partial detail | 54 / 0 | 38/38 |
| Hosted held-out (earlier run) | 4/4 | 15/16; one partial detail | 67 / 2 | 35/35 |

The [baseline](milestones/experience-evaluation/evidence/BASELINE_REVIEW_2026-10-22.json), [refined](milestones/experience-evaluation/evidence/REFINED_REVIEW_2026-10-22.json), [native held-out](milestones/experience-evaluation/evidence/HELDOUT_REVIEW_2026-10-22.json) and [hosted](milestones/experience-evaluation/evidence/HOSTED_REVIEW_2026-10-22.json) reviews retain per-fact judgments and claim rationale. Reviewer segmentation differs from RAGAS statement decomposition; those denominators are not interchangeable. All 249 returned contexts pass source-integrity checks. The two unanswerable/ambiguous controls independently pass honest coverage-gap and clarification behavior and remain outside metric denominators.

The refinement removes 20 explicitly out-of-scope initial sources: **20/46 before versus 0/45 after** across development initial retrievals. Across the six explicitly scoped questions alone, the corresponding counts are 20/38 and 0/37. It adds source-form defaults, fiscal-quarter document filters, safe empty filters and preserved original/amended versions. Mixed-source questions stay broad. Direct worker handlers also retain company/year metadata for hosted routing. No reingestion is needed.

Remaining limits are substantive:

- The held-out annual-segment wording is not recognized by the narrow annual-form parser, so two quarterly sources enter initial retrieval. The native final answer correctly uses annual figures and distinguishes market versus segment breakdowns. This unrecognized phrasing is retained as a held-out limitation, without post-holdout prompt tuning.
- Mixed amendment/interim requests initially prioritize the two annual versions; the worker must explicitly request a 10-Q form for interim context. This combination is not covered by the twelve-question metric suite.
- Native customer-definition coverage leaves one reference detail partial. Native context recall 0.9375 reflects one reference-support gap, despite all generated held-out statements receiving faithfulness 1.
- Hosted customer-definition prose wrongly treats a licensing relationship as excluding chip purchases. Hosted segment prose overstates nesting of the whole Data Center market. Both are useful answers with unsupported interpretations. **RAGAS faithfulness scores all four earlier hosted answers as 1 anyway** (the 2026-10-24 rerun scores 0.9038). That ceiling is not 100% factual accuracy; independent review catches errors the judge misses.
- Native bounded source/calibration checks pass. Hosted semantic acceptance remains limited by those two material overstatements. No claim is made that the full five-agent application or deployment passes from these direct-worker results.

## Latency, providers and cost

This section reports the 2026-10-22 runs and their routing (NVIDIA and Nebius, policy m11-v2 era). The 2026-10-24 rerun's routing (19 NVIDIA rounds, 3 Nebius rounds, policy m11-v3), timings and cost are in [Hosted RAGAS rerun](#hosted-ragas-rerun-with-policy-m11-v3-2026-10-24) and [Provider comparison and per-query cost](#provider-comparison-and-per-query-cost-2026-10-24).

| Cohort | Median retrieval s | Median model wait s | Median answer TTFT s | Median total s | Total range s |
| --- | ---: | ---: | ---: | ---: | ---: |
| baseline | 1.1135 | 16.7070 | 12.9540 | 18.2895 | 14.6900–24.9360 |
| refined | 2.6200 | 17.0590 | 13.9635 | 20.1540 | 16.1550–37.8580 |
| heldout | 3.8305 | 17.5905 | 14.7785 | 20.5715 | 20.1570–22.0200 |
| hosted_heldout | 2.4690 | 17.5775 | 17.8630 | 20.1415 | 12.9520–102.8030 |

The CSV includes every per-query measurement. Retrieval time includes local embedding, Chroma search and source inspections, including citation verification. Model wait subtracts measured dynamic-tool handler time from the model stream; it includes local transport/startup and scheduling, not isolated GPU computation. TTFT measures first answer prose. Model-stream time including tools and other timing fields remain in input artifacts. These are descriptive local timings: native generation uses concurrency two, hosted capture one; some runs overlap judges/tests. They do not establish an intrinsic latency gain/loss or Cloud Run cold/warm behavior. With n=4 or n=8, nearest-rank p95 equals the observed maximum; no population confidence interval is claimed.

Hosted generation routes to NVIDIA `nvidia/nemotron-3.5-super-vl-120b-a12b` and Nebius `deepseek-ai/DeepSeek-V4-Flash-0731`. Two requests recover from NVIDIA HTTP500/read-timeout failures through Nebius; both still complete. NVIDIA is attempted in three requests and returns usage-bearing rounds in two; Nebius returns usage-bearing rounds in three. Route attempts overlap on both recovery cases. This is a paired Codex-versus-routed-profile check, not an isolated comparison of two providers on equivalent tasks.

| Serving provider | Usage-bearing rounds | Prompt tokens | Completion tokens | Configured-price estimate USD |
| --- | ---: | ---: | ---: | ---: |
| NVIDIA | 8 | 56,113 | 643 | 0.00000000 |
| Nebius | 7 | 51,174 | 3,953 | 0.00827120 |
| Total | 15 | 107,287 | 4,596 | 0.00827120 |

The four earlier hosted question-runs (2026-10-22) average **$0.00206780** in reported token-based estimates. All 15 usage-bearing rounds expose counts; failed attempts may lack usage and are not assumed to have verified zero billing. Prices are the versioned routing configuration, and these numbers are not an account invoice. Local Codex generation/judging and ONNX embeddings consume no direct provider-key API calls; subscription fees and unexposed token usage are excluded. Zero Tavily calls occur in this static evaluation. No Cloud Run operating cost is measured. [M11](milestones/provider-routing/README.md) owns the earlier controlled serving-model comparison and routing evidence.

## Reproduction and verification

The [root README](../README.md#static-filing-ragas) owns runnable commands. [Recorded inputs](milestones/experience-evaluation/evidence/INPUT_MANIFEST_2026-10-22.json) preserve exact answer strings and model-visible context dictionaries for all four cohorts. They can be rescored without rerunning generation or querying Chroma. The arithmetic replay checks the published scores without a judge call. An actual score-command replay from the published held-out input also reproduces all 16 values using 62 cached judgments and zero Chroma/model calls ([input replay](milestones/experience-evaluation/evidence/INPUT_REPLAY_2026-10-22.json)). New stochastic judge/generation runs need not reproduce identical values.

The [acceptance record](milestones/experience-evaluation/evidence/ACCEPTANCE_2026-10-22.json) contains final regression, link, credential and runtime checks. The [independent report audit](milestones/experience-evaluation/evidence/REPORT_REVIEW_2026-10-22.json) passes 164 consistency checks, including a second recomputation of all 96 values; maximum numeric error is 8.77e-8. The [Linux container check](milestones/experience-evaluation/evidence/CONTAINER_2026-10-22.json) uses actual scoped Chroma retrieval and citation verification with a deterministic model fixture, plus actual FastAPI capability SSE. It is not a hosted model benchmark. Its first ASGI harness omitted application lifespan initialization; initializing lifespan fixes that harness failure, and the repeated check passes.

Those historical static-RAG measurements do not establish full-application or deployed behavior; the M14 results below are separate. Rylan Wade's personal process log remains a template.

## Earlier engineering evidence

| Area | Measured evidence |
| --- | --- |
| Additional Tavily users | [M12 comparison](milestones/risk-live-check/evidence/COMPARISON_2026-10-22.md): six matched local Codex cases per configuration. Research baseline and both uses each score 41/48 rubric points; useful answers are 5/6 and 6/6, with one and zero critical workflow failures. Calls are 14 and 23; estimated credits 28 and 46. Risk supplies specific later context but does not establish an overall quality win. All 181 source inspections return 200. Hosted, browser replay and post-comparison date validation remain separate; these are not RAGAS scores or Cloud Run measurements. |
| Hosted provider routing | [M11 acceptance](milestones/provider-routing/evidence/ACCEPTANCE_2026-10-20.json) records real NVIDIA/Nebius application calls, Codex/Hosted browser switching, source inspection, controlled worker comparisons and two concurrent Linux requests invoking every specialist. Both full requests remain partial: filing/risk coverage and completion checks retain gaps, and AMD's live acquisition hit the Tavily monthly stop configured at that time (removed afterwards). This is not a passing full-workflow quality result. |
| Source preparation | 46 verified selected bodies/extractions; source and hash checks in [M2](milestones/source-preparation/README.md) |
| Filings Research | 19 focused tests; four company turns, one direct worker, browser/source checks, and failure probes in [M3](milestones/filings-research/README.md) |
| Local container | 22 focused tests; cited SSE, browser, auth isolation, cancellation, and model failure in [M4](milestones/local-container/README.md) |
| Financial Data | 31 focused tests; 32 annual references, four direct workers, browser and Docker checks in [M5](milestones/financial-data/README.md) |
| Quant and PM workflows | Latest 118 tests; 30 chats: 24 complete, four partial, one clarification, one coverage gap; 215 source checks, 85 calculations, 17 replayed bundles, eight browser checks, six Linux fixtures in [M6](milestones/quant/README.md) |
| M7–M9 engineering review | 192 regression tests; [first 48 sealed cases](milestones/supervisor/evidence/review-round-1/README.md): 416 source inspections, 136 replayed calculations, 44 passes and four unverified setup/basis conditions; [second 24 new cases](milestones/supervisor/evidence/review-round-2/README.md): 190 source inspections, 73 replayed calculations and 24 reviewer passes |
| Current Developments and shared live MCP | [M10 acceptance](milestones/current-developments/README.md) separates direct-worker, native API, browser, Linux-container, failure-fixture, credit-ledger and image-safety checks. Dated evidence records identify the runtime they measure. |
| Whole-request usefulness | 265 frozen regression tests; [final independent review](milestones/current-developments/evidence/HOLDOUT_FINAL_2026-10-19.json): four fresh casual questions, four useful answers, zero critical failures, mean 7.75/8. [Initial 18 captures](milestones/current-developments/evidence/HOLDOUT_2026-10-19.json) and [iteration 2's six captures](milestones/current-developments/evidence/HOLDOUT_ITERATION2_2026-10-19.json) retain their failures and runtime hashes. |
| Calculation-lineage validation | Two additional [fresh filings-only checks](milestones/current-developments/evidence/HOLDOUT_VALIDATION_2026-10-19.json) complete without web tools on a separately recorded runtime. These verify the lineage fix and remain separate from the four-question usefulness result. |
| Codebase cleanup | 271 frozen regression tests; [C1](milestones/cleanup/README.md) verifies final SSE answer/source capture, partial status, required review checks, sentence repair, native calculations and the Linux container without new Tavily calls. |
| Agent activity UI | 278 regression tests pass on 2026-10-19. [Browser fixtures](../tests/test_agent_activity.py) check repeated calls, timing, shared selection, source inspection, interrupted requests, keyboard focus, and phone layout. [API checks](../tests/test_supervisor_api.py) verify lifecycle timestamps; [review checks](../tests/test_request_plan.py) retain failed review status. A native AMD filings-only browser run completes through Data, Quant and Reviewer with source inspection and Stop verified. The Linux container serves the activity asset and completes a capability request in Chromium. These checks use zero Tavily calls. |

The PM questions and original exploratory responses are in [research](research/pm-exploration/README.md). Their labels reflect reviewed outcomes on that set, not accuracy on unseen questions. Native subscription, direct-worker, fixture, browser, Docker, and deployed-provider results are distinct.

The final usefulness review uses four independently written questions withheld until one-shot captures complete on a frozen runtime. A separate reviewer checks requested-output coverage, useful synthesis, provenance and honest limits against returned source text. The release gate requires at least 85% useful answers and zero critical failures; this four-case result is a bounded engineering check, not a general accuracy estimate or formal RAGAS score. Median total latency is 91.256 seconds and median answer-token time to first token is 75.828 seconds, including application queue time and concurrent development requests. These are local subscription/Tavily measurements, with no Cloud Run cold-start or generation-provider comparison claim. One minor editorial defect remains in the captured answers.

The earlier local timings do not establish the separately measured M14 results below.

## Cloud Run deployment (2026-10-24)

**Measured public Cloud Run**, UTC 2026-10-25, product `caa841b`; final revision `csci599-a2-00003-5c9`. [Deployment report](milestones/deployment/evidence/FINAL_REPORT.md), [measurements](milestones/deployment/evidence/MEASUREMENTS.json), [probe review](milestones/deployment/evidence/PROBE_REVIEW.md). URL redacted; ignored `.cloud-run-url` holds the live address.

| Public SSE check | n | Answer TTFT s | Total s | Basis |
| --- | ---: | ---: | ---: | --- |
| Natural idle cold | 1 | 47.6834 | 51.1905 | First request after logged final-revision shutdown; startup follows request |
| Matched warm | 3 | 19.0192 median | 22.6053 median | Same AMD amendment question; total range 16.8933–33.2428 |
| Frozen public probes | 55 | 38.42 median (29 token-emitting requests) | 21.27 median, 201.92 max | Mixed workloads; 53 HTTP 200 and two expected 422; one G13 bare SSE error |
| Four simultaneous requests | 4 | 16.45–87.62 | 20.58–92.09 | Batch 92.2496 s; all complete/cited; source/request isolation verified |

Cold and warm adaptive model/tool rounds vary; n=1 cold and n=3 warm are descriptive observations, not a population benchmark. The forced manual-reactivation diagnostics (including one 500 and a container that restarted before the next request) are retained and excluded from the natural-idle headline.

### Deployed static RAGAS

The same static Research worker runs through the public service, web search disabled; local Codex judges the unchanged development and original held-out fixtures with the same four RAGAS 0.4.3 metrics and reference erratum. All 48 values are present and arithmetically replayed. These scores exclude supervisor, review and Tavily quality. [New JSON](evaluation-deployed-ragas.json), [method and prior-hosted comparison](milestones/deployment/evidence/RAGAS_DEPLOYED.md).

| Cohort | n | Faithfulness | Answer relevance | Context precision | Context recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| deployed_development | 8 | 0.9693 | 0.7778 | 0.6881 | 0.9583 |
| deployed_heldout | 4 | 0.9500 | 0.8043 | 0.8553 | 0.7000 |

| Static worker cohort | Retrieval median s | Model wait median s | Worker TTFT median s | Total median s | Hosted generation estimate |
| --- | ---: | ---: | ---: | ---: | ---: |
| deployed_development | 0.954 | 7.495 | 7.136 | 8.837 | $0.01781052 |
| deployed_heldout | 0.889 | 3.928 | 3.250 | 4.614 | $0.00373198 |

The 12 static captures cost $0.02154250 ($0.00179521/request), with zero Tavily/Gemini calls; local subscription judge/embedding fees are excluded. Held-out recall is 0.7000 (Intel 14A case 0, customer-definition case 0.8), retained unchanged. Small stochastic cohorts and judge limitations prevent causal claims about deployment quality. Two missing precision values caused by Windows process cleanup were retried without replacing available numeric scores.

### Memory, cost and provider basis

Highest observed Cloud Monitoring memory sample is **1087.1 MiB** under 2 GiB; process RSS high water is **502.3 MiB** on the measurement revision. SQLite is 213,553,152 bytes plus WAL/SHM, writable in place; no explicit `/tmp` index copy occurs. Local Docker shows a 233 MB writable layer. Cloud overlay copy-up bytes and instantaneous cgroup peak are not separately available; monitoring samples can miss short peaks.

Frozen query provider estimates: median **$0.00380266**, mean **$0.01402328**, maximum **$0.10745938**, over 55 attempted requests including two 422s. Matched warm mean is **$0.00808521**, plus approximately **$0.00065555** gross serial Cloud Run compute before credits/free tier. Concurrency shares allocation, so do not sum serial compute estimates for simultaneous requests. All-phase model estimates and 90 estimated Tavily credits are in [USAGE](milestones/deployment/evidence/USAGE.md); one canceled request lacks final usage.

Cloud Run telemetry observes 2831.180 billable seconds, giving a baseline **$0.082104** at one CPU/2 GiB using [published request-based prices](https://cloud.google.com/run/pricing). This is an estimate, not an invoice: free allowances/credits, request fees, egress, storage, secrets and extra startup CPU boost are not included. Provider usage traces are reconciled against per-instance ledger totals, allowing microdollar truncation; dashboards remain authoritative. Routing is observed on NVIDIA, Nebius and capped Gemini. Different roles/input sizes prevent an isolated provider-speed comparison.

All 10 live-source inspection links and 14 final Quant/source/artifact links return HTTP 200 across separate requests. The same Tavily tool is invoked by Research and Current Developments in one extra compound request. Chrome/SSE/Stop checks pass. Product limitations and the failed official-update probe remain explicit in the linked report; these results do not imply that every query passes.

### UI-first startup follow-up — 2026-10-25 UTC

**Basis:** release `b4640e2`, Cloud Run revision `csci599-a2-00005-zxh`, minimum zero, one natural-idle cold sample and separate warm samples. [Report](milestones/deployment/evidence/STARTUP_REPORT.md) and [measurement record](milestones/deployment/evidence/STARTUP_MEASUREMENTS.json) preserve browser/server timing, restart proof and usage. Earlier results above retain their original release and basis.

| Check | Measured result |
| --- | --- |
| Cold root server response | 3.8603 s; earlier slow root request 16.6755 s on the same logging basis |
| Cold browser first contentful paint / engine ready | 4.624 / 17.9443 s after navigation |
| Warm browser DOM content loaded (n=2) | 0.3537 / 0.4105 s |
| Question during initialization | 25.8123 s TTFT, 28.8270 s total; complete cited answer, no error |
| Matched warm question (n=3) | Median 10.4047 s TTFT, 13.6141 s total; mean provider estimate $0.00887313 |
| Highest observed memory sample | 1082.7 MiB under 2 GiB; sampling can miss short peaks |

The primary improvement is earlier page display while preparation continues. Full engine readiness remains about 17 seconds from instance start in this sample. Warm answer differences do not isolate startup changes from variable tool rounds and provider latency. All eight bounded public regressions complete, all 78 source/artifact links return 200, and the four simultaneous requests complete in 89.832 s. Chrome verifies timeline, provider/model cards, routing, citations, Stop and SSE order. The suite passes 408 tests. Exact retrieval results match the earlier image across all 12 published RAGAS questions; no new generation/judge score is claimed. Provider spend is in [USAGE](milestones/deployment/evidence/USAGE.md). Original filing citations survive replacement; temporary Quant/live artifacts remain instance-local.

### Main release verification (2026-10-25)

Source `86633da` integrates the hardening, deployment, and UI-first branches into remote `main`. The standard Dockerfile builds the image deployed as revision `csci599-a2-00006-gzj`, with matching platform digest and 100% traffic at verification. Application source is unchanged from `b4640e2`. [Release record](milestones/deployment/evidence/MAIN_RELEASE_2026-10-25.json) summarizes existing checks; this documentation update makes no new runtime or provider calls.

| Check | Result |
| --- | --- |
| Current regression suite | 408 passed in 124.52 seconds; explicit `tests/` discovery |
| Offline retrieval equivalence | All 12 published questions match the earlier deployment exactly; 11,764 chunks and the same corpus fingerprint |
| First post-deployment browser visit | DOM content loaded 0.4158 s; engine ready 11.3105 s |
| Warm browser reload | DOM content loaded 0.3333 s; engine ready 0.5045 s |
| Public application requests | Eight HTTP 200 responses: seven completed, one partial; no SSE error events |
| Four simultaneous requests | 74.3342 s batch; three completed and one partial Qualcomm business summary |
| Source and artifact inspection | All 87 links return HTTP 200 |
| Chrome/SSE | Routing before usage; token before answer before completion; citations, timeline, model cards, and Stop verified; no page errors |
| Public eight-request generation estimate | $0.07365192; excludes separate browser checks and unreported canceled usage |

The Qualcomm response retains useful filing findings but lacks a strategy passage and removes unsupported claims; it remains partial. The first post-deployment visit is not a natural-idle cold-start measurement. These checks do not replace the earlier formal RAGAS cohorts or establish general answer accuracy. The current application keeps the earlier documented product limitations; documentation changes do not imply fixes.
