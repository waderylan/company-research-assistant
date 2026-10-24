# M15 — Pre-deploy hardening

Owner: Rylan Wade. The [milestone index](../README.md) owns order and status. This is a bounded local increment that precedes [M14](../deployment/README.md). It makes the local application and its documents ready for a strict grader. The agent prompt is [IMPLEMENTATION_PROMPT.md](IMPLEMENTATION_PROMPT.md).

## Outcome

- Ordinary and unexpected prompts get useful, planner-written answers; none returns a bare coverage error.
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

## Acceptance

1. The frozen probe set passes locally on the built container, with the baseline-versus-final table recorded.
2. Nebius, NVIDIA and Gemini appear in traces of ordinary turns with their routing reasons; Gemini and NVIDIA failover is tested with injected failures.
3. Two specialists call the same `tavily_search` tool in traced turns.
4. RAGAS reports four metrics for the final routing, with earlier numbers retained.
5. Documentation checks in [AGENTS.md](../../../AGENTS.md) §6 pass and every §5 item that can exist pre-deployment is present.

## Evidence

Baseline, final probe results, usage ledger and the routing comparison are under `evidence/` and `docs/research/`. Record only measured results.
