# Grading-readiness Cloud Run release (2026-10-27 UTC)

Owner: Rylan Wade. [Recorded requests](GRADING_READINESS_RELEASE_2026-10-27.json) retain questions, answers, request IDs, citations, actual routes/models, token usage, acquisition outcomes and terminal status. Earlier preparation and deployment evidence retains its original identity.

## Release identity

- Runtime source: `91d9618a2994a2df2d1fe6a64162ce3b50727b09`, following implementation commits `3790cff` and `a6130fc`. Normalized source hashes match the locally verified image. This release adds verification documents without changing runtime code.
- Cloud Run: `csci599-a2-00016-geq`, Ready, promoted from a tagged review URL to 100% public traffic. The public address is unchanged and recorded in ignored `.cloud-run-url`.
- Published OCI index: `sha256:8024408b0d79d757bc74de8b7ecdb8a93f4b1ffe2342495f19381bb9fcf770cd`. Its Linux amd64 manifest matches the serving digest `sha256:2f2c44c510dab4c87e020b333096ecdd6989cce850caaab53b83ad3f360d6656`.
- Preserved runtime settings and secret references: API generation, capped optional Gemini review, risk live checks off, one CPU, 2 GiB, concurrency four, 900-second timeout, maximum one instance.
- Corpus: 46 documents, 11,764 chunks; fingerprint `970284235e0d647542d02ddd1327fd964a74ccb2b39b7a4f8b7dbaa92fda4176`.

## Acceptance results

The staged pass has 14 HTTP 200 terminal responses: 11 completed, two partial, one expected coverage gap. After promotion, a fresh public Qualcomm request and the completed browser request both succeed. One further browser request is canceled deliberately: 17 generation requests total. These counts do not measure factual accuracy.

| Check | Observed result |
| --- | --- |
| A1/A2 | AMD FY2025 revenue $34.639B survives mixed requests. A1 retrieves $9.455B current liabilities from the filing balance sheet; A2 also returns strategy. |
| A3 | Both Q4 values pass: revenue $10.270B and gross profit $5.577B, annual minus compatible nine-month inputs with C/F lineage. Status remains partial because Data cannot verify its written summary; no requested calculation is missing. |
| A4/A9 | NVIDIA FY2024/FY2025 revenue $60.922B/$130.497B gives 114.2% growth. AMD annual revenue/gross profit is $34.639B/$17.152B, with correct fiscal intervals. |
| A5/A6 | AMD revenue plus NVIDIA-only dated news completes; AMD FY2026 filing request returns an explicit coverage gap. |
| A8 public browser | Corrected 15% units / 31% ASP and transposition are explained with original/amended identities. 75 real token events arrive before worker completion; source inspection, model cards, timeline, Stop and desktop/390px layout pass with zero page errors. |
| A10 — unfinished | Intel comparison remains partial. Review removes unsupported content and the FY2025 after-quote, so the requested before/after quotation acceptance fails. Disabled web checks are described truthfully. |
| A12 / outside company | Bounded capability explanation and dated Apple web update complete. |
| A15 | Research and Current Developments make uncached `tavily_search` calls to `tavily-mcp` for distinct official-update and news purposes; separate filing and web citations survive. The official-update request completes in this run. |
| A16 | All five specialists execute; revenue, checked FY2025 growth, filed driver, before/after export-risk citations and dated news survive. Final status completes. Quant/Research partial worker outcomes and unnecessary unavailable FY2024-growth commentary remain recorded. |
| Inspection / concurrency | All 50 distinct source/original/snapshot/calculation/download URLs return 200. Overlapping AMD and Intel requests retain isolated company evidence. |
| Public service | Fresh Qualcomm FY2025 revenue $44.284B completes after promotion. Service inspection confirms the new revision receives 100% traffic. |

## Cost and remaining limits

Known generation estimates total **$0.18525727**, from retained provider usage across 16 terminal responses. Actual serving models include Nebius `deepseek-ai/DeepSeek-V4-Flash-0731`, NVIDIA `nvidia/nemotron-3.5-super-vl-120b-a12b`, and Google `gemini-3.8-flash`. Seven uncached Tavily calls are recorded, approximately 14 credits under the existing estimate. Canceled/failed calls with unreported usage, Tavily charges, Cloud Run, local subscriptions and other platform costs are excluded. These are token estimates, not invoices.

A10 is unfinished acceptance work. The Q4 summary partial and unnecessary FY2024-growth commentary are retained limitations; validators are unchanged. A completed status, source identity or HTTP 200 does not establish all answer claims. No new static RAGAS score, natural-idle cold sample or independently provisioned TA project is claimed. Existing 450-test, source-verification, fresh-index and archive/Docker evidence remains the local reproduction basis.

[Submission](../../../submission.md) tracks reflection finalization, final committed-source ZIP and Brightspace submission. The regenerated archive excludes the uncommitted reflection draft; it must be regenerated after the approved reflection is committed. Raw deployment logs and screenshots remain under ignored `artifacts/release-20261027/`.
