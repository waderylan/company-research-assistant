# Grading-readiness release preparation

Owner: Rylan Wade. Checks run locally on 2026-10-26/27 (UTC 2026-10-27). The [milestone index](../../README.md) remains authoritative; this is a bounded release follow-up, not another milestone sequence.

## Source and evidence basis

- Baseline: `99a43dc`. The first implementation commit repairs scope, evidence, quarter derivation and request logging. [Case records](GRADING_READINESS_CASES.json) retain each exact question, request ID, working-source hashes, source identities, provider attempts, tool outcomes and terminal status. Working-source hashes distinguish pre-commit captures from later UI-only changes.
- Corpus: `m2-v2`, prepared 2026-10-25; fingerprint `970284235e0d647542d02ddd1327fd964a74ccb2b39b7a4f8b7dbaa92fda4176`, 46 documents and 11,764 chunks. Offline source verification reports 46 targets and no failures. The final integrated suite passes 450 tests plus four subtests.
- Local Codex is development evidence. A15 and the browser grounded request use actual hosted providers from the local application, not Cloud Run. No candidate deployment, image publication or traffic shift occurs.
- Read-only Cloud Run inspection retains `csci599-a2-00011-shg` at 100% traffic. Prior deployment and RAGAS records keep their original identities.

## Requirement-to-evidence matrix

| Requirement / case | Observed result |
| --- | --- |
| Requested outputs, A1/A2 | AMD FY2025 revenue $34,639,000,000 survives Data-to-Research composition. A1 retains an explicit current-liabilities evidence gap; A2 retains strategy. |
| Q4 derivation, A3 | Revenue $10,270,000,000 and gross profit $5,577,000,000 derive from annual minus compatible nine-month inputs with C/F lineage. Fixtures repeat Q4, fourth quarter and fourth-quarter wording. |
| Explicit growth year, A4 | NVIDIA FY2024 $60,922,000,000 and FY2025 $130,497,000,000 produce 114.20% growth; FY2026 is not substituted. |
| Output company scope, A5 | Final local Codex follow-up completes with AMD revenue and dated NVIDIA-only news. Initial attempts retain a wire-dateline metadata gap and a reviewer false removal caused by omitted accounting-basis metadata. The parser and reviewer-context regressions repair these demonstrated defects without relaxing validators. |
| Unsupported history, A6/A7 | AMD FY2026 and NVIDIA FY2023 stay explicit coverage gaps; no newer fiscal year substitutes. A7 separately returns Apple web evidence without invoking historical Research. |
| Declared amendments, A8 | Original 31% units / 15% ASP is distinguished from corrected 15% / 31%, with original and amended filing identities; no broad financial restatement is claimed. Ordinary explanations also retrieve declared correction context. |
| Fiscal facts and acquisition, A9/A10 | Correct AMD annual revenue/gross profit; Intel before/after risk quotations distinguish changed wording from new exposure. Skipped web checks are described as disabled, not completed no-finding searches. |
| Capabilities and restrictions, A12/A14 | Bounded complete-sentence role/provider explanation; no pending-deployment claim. Supported revenue survives price/no-web restrictions. |
| Failure isolation, A13 | Existing supervisor fixtures plus new scope regressions preserve valid evidence, skip Quant on empty eligible inputs and bound evidence follow-up. |
| Shared MCP, A15 | Research and Current Developments make uncached `tavily_search` calls on `tavily-mcp` for official verification and news. Official search returns zero sources; the request remains partial with its specific gap. |
| All specialists, A16 | Data, Quant, Risk, Research and Current execute. NVIDIA growth, filed driver, before/after risks and dated external evidence survive; terminal status is completed. |
| Browser/UI | Installed Chrome observes 40 answer-token events before worker completion and terminal completion, actual NVIDIA/Nebius calls with reasons/models, citation inspection, Stop, desktop/phone coverage and agent tables, and no page errors. A finite truncated-SSE fixture retains text, freezes activity and restores controls with an interrupted/unverified status. |
| Quant charts | Fixture previews cover quarter/YTD $2.011B versus $2.950B, negative values, two-year comparisons and a single result. Numeric bar positions prevent overlap; scope/basis labels and separate unit panels preserve values. Cited tables remain primary; expandable charts scroll on phones. Historical bundles are unchanged. |
| Inspection | All 48 distinct local cited source/original/snapshot/calculation/download routes return HTTP 200. This verifies inspection contracts, not factual accuracy. |
| Static RAGAS | Four published regression questions; 16 available values replayed with zero new calls during verification. [Evaluation](../../../evaluation.md#grading-readiness-regression-2026-10-27-utc) owns scores and limits. |

The 14 final application captures include nine completed, four partial and one coverage gap. Two earlier A5 partials remain separately recorded. Counts are transport/outcome evidence, not a quality score.

## Cost and limitations

Retained A15 and browser usage traces total **$0.02722344** in token-estimated generation. Thirteen uncached Tavily calls appear across final cases and both earlier A5 attempts (approximately 26 credits under the existing estimate). These exclude a prior browser request without retained per-call traces, canceled/failed calls with unreported usage, local subscriptions/compute and platform charges. Estimates are not invoices. The [provider dashboards](../../provider-routing/README.md#provider-dashboards) remain authoritative.

The official-source update in A15 is still unsupported. A1's liabilities remain a narrow evidence gap. Source identity, a valid citation and HTTP 200 do not establish all claims' truth. The static cohort does not assess every specialist or news source. No new natural-idle cold sample or independent TA-owned GCP project is provisioned.

## Release and submission handoff

The updated service still requires an authorized deployment and Cloud Run acceptance pass. Local verification does not update the public service. Keep existing resource settings unless a separate change is justified. [Submission](../../../submission.md) owns reflection approval, committed-source final ZIP inspection, and Brightspace ZIP-plus-URL submission.

## Archive reproduction

[Measured record](GRADING_READINESS_ARCHIVE.json): an intermediate source ZIP is extracted to an OS temporary directory outside Git, with intended implementation files overlaid for pre-commit verification. Locked setup takes 19.525 s. A genuinely empty Chroma build takes 1089.970 s (18.17 minutes), producing the same fingerprint and exactly matching all 11,764 archived chunk IDs, texts and metadata. The ONNX model and uv downloads are cached; source originals/prepared data/snapshots are included. No fresh network-download duration is claimed.

Archive-owned evaluation metadata resolves its embedded source revision rather than a parent repository, checks eight fixed reference spans, and independently replays 16 historical saved metric values with no new judge calls. The source revision printed in this intermediate trial identifies its initial archive; prospective code is identified by hashes, not misrepresented as that commit. The final candidate's embedded manifest identifies its eventual committed source.

The standard Linux amd64 Docker build succeeds in 52.010 s with prepared inputs and dependency layers warmed separately. It runs as UID 10001 under one CPU/2 GiB. Sixteen HTTP checks inspect the page/metadata, filing passage/original, frozen financial observations/snapshot, checked growth calculation and CSV/PNG/code/ledger. No provider keys, hosted generation, Tavily or CLI authentication enter this check. Normalized image runtime hashes match the workspace. The local image is `hw2-grading-readiness:661e591a`, ID `sha256:8024408b0d79d757bc74de8b7ecdb8a93f4b1ffe2342495f19381bb9fcf770cd`; it is not pushed. The container is stopped after verification.

The exporter selects current manifest-referenced inputs and active chunks, excludes all Chroma collections and old runs, and embeds revision and payload hashes. Archive manifests bind to committed inventory bytes; formatting-only local line-ending differences preserve all document identities and the corpus fingerprint. Runtime requirements remain separate from the exact evaluation export. Final source export and its manifest checks follow committed implementation changes; the unapproved reflection remains excluded.
