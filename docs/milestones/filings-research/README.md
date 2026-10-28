# M3 — Filings Research

Owner: Rylan Wade.

The worker retrieves scoped filing passages from a persistent CPU MiniLM/Chroma index, inspects exact text, and streams cited answers through the local app. The current index contains 11,764 chunks from 46 documents. It uses 220 WordPiece tokens with 40 overlap, normalized 384-dimensional embeddings, cosine search, and a published index fingerprint that rejects stale or corrupt inputs. Company/year filters are mandatory; form, section, and version filters are optional.

Comparison retrieval covers each selected company/year. Research gets `min(24, max(8, 3 × pairs))` tool calls, capped at 24; other phases get eight. An exhausted budget can yield cited partial findings. Registered citations identify and hash-check exact passages; semantic support still needs review. Historical year-end questions retain their fiscal scope. In the full application, Current Developments owns live events and reactions; Research has narrow official-update search when requested. A direct static worker does not replace live research.

## Worker and application contract

The `m2-v2` corpus includes complete NVIDIA annual MD&A sections. [Architecture](../../architecture.md#rag-pipeline) owns the corpus fingerprint and retrieval contracts; [evaluation](../../evaluation.md) owns measured results.

- `prompts/filings_research.md` and scoped `search_sources`, `find_source_text`, `inspect_source` and `inspect_sources` tools define the role. A direct `research.py agent` run exercises the worker without the supervisor or browser. The graph and browser use the same evidence IDs.
- Initial retrieval contributes passages from every selected company/year pair. Follow-up search cannot broaden scope. Inspecting a registered ID returns its exact text and nearby context, with original filing/version links.
- Sufficient initial evidence allows a direct answer. Bounded caches reuse embeddings and scoped retrieval results while preserving active-index validation. `inspect_sources` reads up to four independent passages together and updates the registry only after every read succeeds.
- Nebius combines completion reporting and streamed answer text in one call. NVIDIA and local Codex retain a separate prose stream. Source checks and final application review apply to both formats.
- A completed answer needs registered citations; unknown IDs, missing cited text, stale index state, and model failure surface as explicit outcomes. This validates provenance, not claim-level support. The browser shows token streaming, route/tool trace, and clickable source passages.
- Local generation uses an authenticated host Codex app-server thread per request. Cancellation closes the owned process. The local subscription trace is not evidence for deployment providers.

```powershell
uv run --locked python scripts/research.py ingest
uv run --locked python scripts/research.py status
uv run --locked python scripts/research.py agent "What does AMD's amended FY2025 MD&A correct?" --company AMD --year 2025
uv run --locked python scripts/demo_research.py
```

The [branch evaluation](../../evaluation.md) covers deployed retrieval, streamed answers and source inspection. Tests cover scoped cache isolation, immutable returned rows, stale-index rejection, atomic batch inspection and genuine incremental completion text.

When extending retrieval, preserve scoped pair coverage, exact source identity, and the published fingerprint. Re-run source inspection and browser checks after changing chunking or embeddings.
