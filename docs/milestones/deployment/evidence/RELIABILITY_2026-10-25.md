# Agent and retrieval reliability — 2026-10-25

This follow-up addresses the failed AMD five-specialist request and the Apple web-only request. The original failures are preserved in the [acceptance record](RELIABILITY_2026-10-25.json), alongside successful baseline retries and failed intermediate candidates. Provider behavior is intermittent; a successful retry alone does not establish a fix.

## Causes and changes

- Apple reproduced a citation-format failure: generated references such as `[W2, published 2026-10-08]` were rejected, and the answer reviewer removed the claims. Normalization now accepts that form only when both the ID and publication date match the registry. Dates remain in prose. Unknown IDs and mismatched dates still fail validation.
- Web tools resolve company-name casing against the requested scope. This fixes a separate path where a plan names `apple` and the tool call uses `Apple`; it does not broaden the company scope.
- Risk tool schemas enumerate actual comparison IDs and correctly ordered fiscal-year citation choices. Successful calls reset the consecutive-error count. Three consecutive invalid calls permit one alternate-provider attempt with the collected evidence and unchanged validators. Batched calls retain paired feedback before switching providers. Nested schema errors identify their JSON path and fields at that location.
- Completion feedback lists available citation IDs. Risk Summary and Current Developments can rewrite an invalidly cited draft once using only registered evidence. The result passes through the original validation and independent answer review. No fabricated ID is mapped to a source by position.
- The earlier AMD retry lost approximately 65 seconds to a stalled NVIDIA request before fallback. NVIDIA tool rounds and time to the first visible answer token now have a 20-second deadline. Once answer prose starts, the deadline is removed to preserve the stream.
- A shorter NVIDIA Company research brief is the first UI preset. It still invokes Financial Data, Quant, Risk Summary, Filings Research, and Current Developments. The original, longer AMD request remains available. Presets supply questions and scope; answers are generated through the ordinary agents and tools.

The original Cloud logs retain the AMD terminal error but not its rejected arguments, so the exact three original calls cannot be reconstructed. The replacement tool-contract tests cover invalid IDs, reversed years, corrected versus consecutive errors, nested fields, provider recovery, and paired batch feedback. No source or citation check is relaxed to force a complete status.

## Filing boundary repair

A failed NVIDIA candidate exposed a distinct retrieval defect. An annual MD&A section ended at a wrapped cross-reference beginning “Item 15 of this Annual Report,” before the actual revenue-growth discussion. Extractor `m2-v2` requires an expected closing SEC Item number and section title, and distinguishes repeated TOC headings from the body.

| NVIDIA annual filing | Earlier MD&A characters | Corrected characters |
| --- | ---: | ---: |
| FY2024 | 1,120 | 53,549 |
| FY2025 | 1,193 | 51,299 |
| FY2026 | 1,277 | 46,736 |

Offline reprocessing verifies all 46 documents. All original body and extracted-text hashes match the earlier corpus. Only these three section boundaries change; AMD, Intel, Qualcomm, and risk-section boundaries remain intact. The rebuilt collection contains 11,764 chunks with fingerprint `970284235e0d647542d02ddd1327fd964a74ccb2b39b7a4f8b7dbaa92fda4176`. Identical texts reuse embeddings under the same pinned configuration; new boundary fragments receive new embeddings. The self-contained Linux image opens this collection and verifies the corrected FY2025 MD&A span without mounts or credentials.

Existing cached installations need:

```powershell
uv run --locked python scripts/collect_sources.py collect --offline
uv run --locked python scripts/research.py ingest
```

Restart the application after reingestion. Fresh collection uses the corrected parser automatically. Earlier source/evaluation records keep their original identities.

## Verified local behavior

| Actual API-profile application request | Total seconds | Result |
| --- | ---: | --- |
| `recent developments at apple` | 31.727 | Complete, registered web evidence |
| Original full AMD FY2024/FY2025 request | 152.845 | Complete, all five specialists |
| NVIDIA Company research brief | 113.342 | Complete, all five specialists |

These are separate sequential requests with actual provider calls and Tavily retrieval/cache behavior recorded per call. They are not deterministic timing guarantees or isolated provider comparisons. The NVIDIA run includes two corrected planner schema errors. The public candidate checks and their exact revision, per-agent timings, provider costs, answers, and source inspection results are recorded separately in the acceptance JSON. Browser checks verify readiness, the exact preset question and company/year selections, and phone layout without submitting an extra model request.

The regression suite passes **420 tests and four subtests**. It covers schema recovery, preserved completion slots, streaming after a slow first-token deadline, citation normalization, evidence-only repair, and extraction boundaries.

## Public Cloud Run acceptance

Candidate revision `csci599-a2-00009-tzf` serves the rebuilt index and corrected runtime. Browser warmup completes before the timed requests. All four requests finish with verified citations and no missing outputs; every invoked specialist reports complete. Both filing/financial workflows invoke all five specialists.

| Request | Total seconds | Estimated generation cost |
| --- | ---: | ---: |
| Apple developments, exact user wording | 19.242 | $0.00732048 |
| Original full AMD request, exact wording | 105.446 | $0.06509162 |
| NVIDIA Company research brief | 124.332 | $0.05919464 |
| Microsoft dated development, outside filing coverage | 19.992 | $0.00688605 |

All 28 cited-source inspection links and eight generated CSV/chart/code/ledger download links return HTTP 200. The preset form selects NVIDIA FY2024/FY2025 without auto-submitting; browser readiness and a 390-pixel viewport pass without page errors or horizontal overflow.

The shorter preset is not consistently faster than the repaired AMD request: it takes longer in this public sample, though both improve on the originally reported 198.8-second failed request. Five sequential specialists, retrieval, tool execution, generation, and independent review still contribute roughly two minutes. Provider stalls, tool corrections, search cache behavior, and output length vary between runs. These four engineering checks do not establish a latency SLA or universal answer accuracy. Costs are token estimates excluding Tavily, Cloud Run, storage, and other platform charges.

The acceptance JSON records normalized runtime file hashes and the rebuilt corpus fingerprint. Committed releases can be checked against those runtime/data hashes; the candidate identity above remains the measured release rather than being retroactively relabeled.

## Static RAGAS rerun

The same four held-out questions run through the direct Filings Research worker with the rebuilt index, hosted generation, and web disabled. The [full report](RELIABILITY_RAGAS_2026-10-25.json) records captured answers/contexts, runtime hashes, all judgments, timings, and costs; the [CSV](RELIABILITY_RAGAS_2026-10-25.csv) contains per-question scores. [Arithmetic verification](RELIABILITY_RAGAS_ARITHMETIC_2026-10-25.json) reproduces all 16 metric values without new model calls.

| Metric | Mean, n=4 |
| --- | ---: |
| Faithfulness | 0.9396 |
| Answer relevance | 0.8007 |
| Context precision | 0.8069 |
| Context recall | 0.8750 |

Mean retrieval time is 0.972 seconds, model wait excluding tools 12.913 seconds, total 13.894 seconds, and answer-token TTFT 9.567 seconds. Generation costs $0.00669494 across the four captures; the local subscription judge makes 62 structured calls. This static worker timing is not full five-specialist application latency.

Limits remain visible: the Intel 14A question has faithfulness 0.8667 and recall 0.5, and the NVIDIA/Qualcomm terminology question has context precision 0.5225. Four stochastic samples do not establish a causal improvement or universal accuracy. Captures precede the final schema-feedback/batch-recovery refinements; captured runtime hashes identify that candidate. The source text, embedding settings, questions, references, and metric algorithms are unchanged. The public acceptance record identifies the final runtime separately.
