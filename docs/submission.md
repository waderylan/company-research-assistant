# Submission checklist

The [assignment](reference/assignment/Assignment_2_Description.md), section 5, requires six deliverables. This page tracks submission packaging; the [milestone index](milestones/README.md) owns implementation status. The branch deployment and evaluation identify the code under review; measured checks do not guarantee that every research question succeeds.

| Deliverable | State | Evidence or remaining action |
| --- | --- | --- |
| Public Cloud Run URL | Branch URL deployed and verified; submission URL selection pending | [Deployment](milestones/deployment/README.md#deployment) identifies the branch URL, image and revision. The default service URL points to a different revision until traffic is promoted. |
| Source ZIP | Export and verify the intended submission revision | Use the [README export command](../README.md#submission-archive). The archive includes committed files only; verify its revision manifest and payload before submission. |
| Architecture | Documented | [architecture.md](architecture.md) covers diagram, state, distinct agent tools, routing dimensions, RAG settings/prompt, and the single-turn state contract. |
| Evaluation | Measured and documented | [evaluation.md](evaluation.md) reports the four RAGAS metrics, fixed questions, retrieval/model/total timing, TTFT, cold/warm samples, provider comparisons, costs, and limits. |
| Personal process log | Finalized and committed | [PROCESS_LOG.md](../PROCESS_LOG.md) contains Rylan Wade's personal reflection across the four required sections. |
| README | Documented | [README.md](../README.md) covers product value, coverage, setup, local operation, provider access, cost estimates, and a deployment recipe using a TA-owned project. |

## Package and submit

1. Confirm the required documents are present and the personal reflection remains Rylan Wade's account of tools, decisions, verification, and lessons.
2. Commit the final files. Export `artifacts/submission.zip` and its manifest from that commit using the README command.
3. Confirm `SUBMISSION_REVISION.json` inside the ZIP and the external manifest match the intended source commit. Inspect payload hashes, finished process log, architecture, evaluation, README, runtime/evaluation requirements, lockfile, `.env.example`, current corpus chunks/metadata/originals and financial snapshots.
4. Keep `.env`, account login files, private keys, generated indexes, local evidence archives, and `AI_TRANSCRIPT.md` out of the ZIP. The default exporter applies these exclusions.
5. Submit the ZIP and public URL to Brightspace. Confirm its deadline and retain the submission receipt; no Brightspace submission is recorded by this repository.

The source archive includes selected verified corpus inputs and rebuilds only its active Chroma index through the documented setup. The deployed image contains prepared runtime data. Neither deployment nor a saved ZIP completes the Brightspace submission.

## Verification and limits

[Evaluation](evaluation.md) owns current RAGAS scores, deployed timings, costs, provider comparisons and answer-quality limits. [Deployment](milestones/deployment/README.md) owns the active branch URL, image identity and runtime settings. The required docs and finalized reflection are present.

The exporter includes committed source plus verified corpus inputs and hashes. Export the intended submission commit after final edits, then verify the ZIP outside Git using the README setup. A final ZIP containing all current branch changes is not yet verified. A separate TA-owned GCP deployment and Brightspace receipt are not recorded.

Static RAGAS covers Filings Research, not all specialist handoffs or live-web factual accuracy. The application is single-turn, so durable conversation persistence is not claimed. Shared MCP tools satisfy the protocol path; A2A is not an additional deliverable.
