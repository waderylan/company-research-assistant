# M15 — Grader readiness

Owner: Rylan Wade. The [milestone index](../README.md) owns order and status. This brief drives an evaluate-and-improve loop on the local application and container: subagents write adversarial grader-style test cases, the main agent runs them, judges the results, and improves the product until the exit criteria hold. It does not restate the [assignment](../../reference/assignment/Assignment_2_Description.md), [architecture](../../architecture.md) or [evaluation](../../evaluation.md); it points to them.

M15 makes no Cloud Run change and measures no Cloud Run behavior. [M14](../deployment/README.md) owns deployment, cold/warm latency, concurrency, cost per query and the public-URL probes. M15 prepares everything that can be edited and verified locally so that M14 deploys a ready build.

## Outcome

A strict grader, who applies the rubric literally and sends generic probes, finds no rubric line the local application and submission files fail. In Assignment 1 the grader scored a domain-scoped agent on off-domain probes (web search, file save) and deducted for "one hard-wired use case." The same grader style is assumed here: probes follow assignment §4.6 (RAG query, real-time query outside the corpus, trace shows agent, provider and rationale) plus generic probes reused across students.

## Known gaps (starting hypotheses, verify before acting)

Each gap names its owning page. Confirm it exists in the current code before fixing; drop any that no longer hold.

1. **Image contents.** `.dockerignore` excludes `chroma_index/`, the corpus, and any `web/` file other than `index.html`, `agent-activity.js` and `web/vendor/`. Cloud Run has no read-only mount. Make the local image self-contained and verify it by running the local container with only runtime environment variables and no mounts.
2. **Default profile.** `GENERATION_PROFILE` defaults to `codex`. The container and browser selector default to the hosted profile when the server runs the `api` profile; the selector never offers a profile the server cannot serve.
3. **Scope.** Requests about unindexed companies or off-domain topics return coverage gaps. The assignment requires useful answers to arbitrary reasonable queries; see decision D1.
4. **Documentation vs. assignment submission item 3.** Compare [architecture](../../architecture.md) with the assignment list: orchestration diagram (the Mermaid source defines `Q[Quant]` twice), state schema (`GraphState` in `src/supervisor.py`), agent responsibilities mapped to the syllabus menu, routing table by dimension, RAG shape with retrieval k and the augmentation template, and the durable-state statement.
5. **Shared MCP.** Research and Risk Summary Tavily use awaits the [M12](../risk-live-check/README.md) caller decision. Tavily credits are finite (see [AGENTS.md](../../../AGENTS.md) §7).
6. **Provider visibility.** Check that the trace shows both serving providers and the rationale on ordinary requests, and that the fallback reason is visible when one provider fails.
7. **Time to first visible progress.** Local median answer TTFT is 75.828 s for full requests. Check how soon the page shows planning and routing events.
8. **README.** Setup, local run, deploy, provider requirements and cost guidance against assignment submission item 6, including a per-query estimate from existing measurements and an instruction to monitor provider usage (Assignment 1 lost a point here). Deploy command text is drafted here; M14 verifies it.
9. **Archive and process log.** File exclusions, the index rebuild command, and the 200–300-word total limit on `PROCESS_LOG.md`, which Rylan Wade writes himself.

## The loop

Run the loop in rounds. Each round has four steps. Stop when the exit criteria hold or when Rylan Wade stops the milestone.

### 1. Subagents author test cases (blind)

- Spawn at least three independent subagents per round with different grader personas: (a) a rubric-literal grader reading the assignment only, (b) a generic-probe grader who tests breadth (off-topic, unindexed company, greetings, ambiguous, follow-up, injection, very long input, concurrency, cancellation), (c) a documentation reviewer who checks submission items against the files.
- Give each subagent the assignment text, the public README and the submission file list. Do not show them source code, prior test cases, or prior results, so they probe as a grader would and do not rationalize the design.
- Each subagent returns a fixed-format case list: id, persona, exact prompt (or document check), why a grader would send it, the rubric line it targets, and a pass condition written before any run. Require at least 15 cases per subagent, including at least five the subagent expects the product to fail.
- The main agent merges, deduplicates and keeps the cases in `evidence/round-N/cases.json`. Cases are frozen before they run. Hold back a fresh set from a new subagent for the final round (see Exit criteria).

### 2. Run locally

- Execute each frozen case against the current local build: browser and API against the local app and container for chat cases, file inspection for documentation cases. Use fixtures and replay where they answer the question. Spend live provider and Tavily credits only within the account limits in [AGENTS.md](../../../AGENTS.md) §7; check dashboards before large runs and keep a usage ledger in the evidence folder.
- Skip any case that needs the deployed service, for example a Cloud Run cold start or a public-URL check. Mark it `deferred to M14` with the reason, and hand the list to M14.
- Record for every run case: exact request, observed response, trace summary (agents, providers, models, routing reasons, tool calls), latency, cost estimate, pass/fail against the pre-written condition.

### 3. Main agent evaluates

- The main agent, not the case author, judges each failure and classifies it: product defect, documentation defect, test-case defect (unfair or ambiguous probe), or accepted limitation. Spawn an independent reviewer subagent to challenge any case the main agent downgrades or accepts.
- Rank defects by rubric weight and by how likely a grader is to hit them. Fix the highest-ranked first.
- Distinguish a defect that generalizes from one tied to a specific prompt. Fix the cause. Do not add prompt-specific branches, keyword lists or hard-coded answers to pass a case; a case that passes only because of such a branch counts as a failure.

### 4. Improve and re-run

- Make the smallest general change that fixes the defect, add a regression test only when it protects behavior that a plausible change could break ([AGENTS.md](../../../AGENTS.md) §5), and re-run the whole frozen set, not only the failing case, to catch regressions.
- Record per-round counts: cases, passes, failures by class, deferred cases, fixes made, and cases re-run. Keep failed-round evidence; do not overwrite it.
- Start the next round with fresh subagents and new cases that target what the previous round missed.

## Scope of fixes

Fixes belong in the owning pages and code, not in this milestone page. Expected areas, all editable and testable locally:

- Local image build, `.dockerignore`, runtime profile default, and static assets.
- Request understanding and scope handling, subject to D1; redirect messages and example questions.
- Early trace events and provider/model display in the activity view.
- Routing table, state schema, agent mapping, RAG template and diagram in [architecture](../../architecture.md).
- README setup, local run, deploy command text, index rebuild, provider requirements and cost guidance.
- Tavily failure and quota behavior, shared-MCP trace evidence locally, and the M12 caller decision.

Update each owning page as behavior changes and keep each fact in one place.

## Out of scope

Handled by [M14](../deployment/README.md): creating or changing any Cloud Run service, pushing images, the public URL, Cloud Run cold/warm latency, concurrency and instance settings, deployed cost per query, a deployed RAGAS rerun, and live-URL probes. Do not edit `docs/evaluation.md` with deployment numbers.

## Exit criteria

1. The last two consecutive rounds each contain zero product or documentation defects of rubric weight among the cases that can run locally, measured on cases the implementing agent had not seen before that round. The final round's cases come from a subagent that has seen no earlier cases or results.
2. The local container, built from a clean checkout and run with only runtime environment variables and no mounts, passes the final frozen set.
3. Every submission item in assignment §5 that can exist before deployment is present and matches its description, verified by the documentation-reviewer subagent against a clean export of the repository. Items that depend on deployment are listed as handoffs to M14.
4. A list of deferred cases and the claims they test is handed to M14.
5. Documentation, link and path checks in [AGENTS.md](../../../AGENTS.md) §6 pass.

## Handoffs to M14

- A self-contained image, hosted default profile, scope handling, early trace events and finished documentation.
- The deferred case list with each pass condition.
- Draft deploy and cost text for M14 to verify against a real deployment.
- `PROCESS_LOG.md` remains Rylan Wade's own 200–300-word reflection. The implementing agent only reminds him; it does not draft it.

## Subsequent user direction — 2026-10-24

Rylan Wade rejects the extra grounding reviewer and the M15 appearance changes. The extra reviewer, its fallback table, prompt, model route and configuration flag are removed. The pre-M15 styling, answer renderer and compact activity cards are retained; scope banner, extra model rows and input-help row are removed. Provider/model/rationale remain in the existing expandable details and trace. This direction supersedes the banner and primary-model-row requirements above. Functional scope, input validation and three-year support remain.

## Selected decisions — 2026-10-24

- **D1 Scope:** unindexed public companies receive qualitative Current Developments web-only answers labeled in the first sentence as not filing-grounded, without filing-derived figures, ratios or quotations. Off-domain requests receive a coverage redirect and examples. Greetings and capability descriptions use local facts; prior-turn-dependent requests ask for company and period. Traces record tier and reason.
- **D2 Index delivery:** bake the index, runtime corpus, original downloads, ONNX artifact, prompts and all browser assets into the image. Runtime needs no mounts.
- **D3 Tavily:** retain Research official-update checks; Risk per-finding searches are opt-in. Explicit post-filing questions retain Current Developments. There is no provider or Tavily credit ceiling in code. Quota/rate-limit failures retain filing findings where possible and identify temporary live-search unavailability. [M12](../risk-live-check/README.md) owns the selected caller policy.
- **D4 Budget:** three rounds, approximately 150 Tavily credits at most per round. Prefer fixture/replay checks, inspect account usage before large live batches and preserve a per-round usage ledger.

## Evidence

The [2026-10-24 report](evidence/WRAP_UP_2026-10-24.md) records implemented fixes, verification, unresolved defects and the user-requested stop during round 3. Frozen cases and observations remain in `evidence/round-N/`; large raw captures remain in ignored `artifacts/`. The exit criteria have not been demonstrated. This brief remains the contract for any resumed work; no further run is scheduled.
