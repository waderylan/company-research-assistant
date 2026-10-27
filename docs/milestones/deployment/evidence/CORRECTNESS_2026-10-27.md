# Quotation coverage and filed-fact retrieval

Owner: Rylan Wade. [Application evidence](CORRECTNESS_2026-10-27.json) identifies the
working runtime hashes, exact questions, answers, sources, provider usage and checks.

## Behavior

- Explicit quotations are source-scoped output requirements. Coverage checks require
  actual quoted wording from the requested company, fiscal year and optional version;
  citations alone cannot satisfy them. Ellipses preserve the order of exact source
  fragments. Risk Summary also validates its own answer. General quote-both requests
  select focused paired disclosures; explicitly requested additions/removals retain
  their absence semantics and can report an honest quotation gap.
- Literal filed labels complement semantic retrieval. Planned labels receive scoped
  lookups before generation; `find_source_text` also supports adaptive searches.
  Results retain existing chunk IDs and hashes. Bounded table context preserves dates,
  units and rows through generation, review and source inspection. No financial
  metric/value, issuer answer or expected risk passage is encoded in the fix.

## Verification

- `uv run --locked pytest -q tests`: 463 passed plus four subtests, 308.46 seconds.
  Adversarial cases cover missing/fabricated/miscited quotes, explicit ellipses,
  omitted planner fields, rules-mode worker completion, multi-issuer scopes and
  sparse table labels outside the original reproduction.
- Five development Codex probes return AMD FY2025 revenue/liabilities, Intel and
  NVIDIA before/after quotations, AMD FY2024 current assets, and Intel FY2025 payables.
- On the final frozen runtime, the actual API profile supplies both Intel quotations
  with checked source scope; installed Chrome returns AMD revenue and $9,455 million
  current liabilities with working filing inspection and no page errors. The four
  final source-inspection routes return HTTP 200. HTTP success alone does not prove
  semantic correctness; source text and requested-output coverage are inspected.
- Three API attempts cost $0.08116386 in known token estimates, including the initial
  partial risk answer that motivates constrained finding selection. No Tavily calls
  occur. Subscription allocation, unreported failed usage and platform fees are unknown.
- The [four-question static regression](CORRECTNESS_RAGAS_2026-10-27.json),
  [CSV](CORRECTNESS_RAGAS_2026-10-27.csv), and
  [arithmetic replay](CORRECTNESS_RAGAS_VERIFY_2026-10-27.json) retain all 16 metrics.
  These are published regression questions, not a new unseen test set. The fixed
  source references never enter generation. [Evaluation](../../../evaluation.md)
  owns the scores and interpretation limits.

Literal matching checks provenance rather than all interpretation. Static RAGAS
scores only Filings Research; the full-application API/browser checks are separate.
Raw development output remains under ignored `artifacts/correctness-fix-42c6308e/`.
