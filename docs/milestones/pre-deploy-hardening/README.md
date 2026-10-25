# M15 — Pre-deploy hardening

Owner: Rylan Wade. The [milestone index](../README.md) owns order and status. This records local hardening before [M14](../deployment/README.md). The [original implementation brief](IMPLEMENTATION_PROMPT.md) preserves the authorized plan; measured outcomes below take precedence over its acceptance targets.

## Outcome

- The planner writes scope-aware greeting, capability, off-domain, and clarification replies. Covered research runs workers; unsupported scope and missing evidence remain explicit.
- Companies outside the four indexed issuers get a labeled web-only update through the shared Tavily MCP.
- Nebius and NVIDIA serve normal turns and Gemini reviews small inputs; every provider and the routing reason are visible per agent card and in the trace.
- The local image is self-contained: index, corpus, embedding model and all browser assets, with no mounts.
- `docs/architecture.md`, the README and `docs/evaluation.md` contain every item in assignment §5 that can exist before deployment.

## Scope

- `POST /api/chat` accepts a bare `question`; companies and fiscal years are inferred when omitted.
- The Request Planner classifies scope and writes short replies for greetings, off-domain requests and missing context from a fact sheet.
- Current Developments gains a web-only mode for unindexed public companies.
- Gemini 3.8 Flash joins Nebius DeepSeek V4 Flash and NVIDIA as the answer reviewer for inputs up to 15,000 tokens (Nebius reviews larger ones, which cost less there); Gemini never plans, runs workers or serves long contexts. NVIDIA stays. Policy `m11-v3`.
- Risk Summary's automatic Tavily search defaults off.
- Small UI additions: provider and model on each agent card, a one-line routing summary, the server's rejection reason.
- Hosted RAGAS rerun with the final routing, same dataset, judge and metrics.
- Per-turn request and answer logging (`REQUEST_LOG`).

## Out of scope

- Cloud Run, pushing images, the public URL, cold/warm latency, concurrency and deployed cost belong to M14.
- No new agents, no durable-state store, no health-signal routing, no iterative improvement loops.
- `PROCESS_LOG.md` is Rylan Wade's own reflection.

## Recorded verification

1. The [probe summary](evidence/SUMMARY.md) retains baseline, final, and finish-up cohorts. The final bare finish-up counts are 22 Pass, 6 Partial, and 0 Fail out of 28; this is a bounded local result, not universal answer accuracy.
2. Nebius, NVIDIA and Gemini appear in traces of ordinary turns with their routing reasons; Gemini and NVIDIA failover is tested with injected failures.
3. Two specialists call the same `tavily_search` tool in traced turns.
4. RAGAS reports four metrics for the final routing, with earlier numbers retained.
5. Documentation checks in [AGENTS.md](../../../AGENTS.md) §6 pass and every §5 item that can exist pre-deployment is present.

## Evidence

Baseline, final probe results, usage ledger and the routing comparison are under `evidence/` and `docs/research/`. Record only measured results.
