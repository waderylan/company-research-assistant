# Submission checklist

The [assignment](reference/assignment/Assignment_2_Description.md), section 5, requires six deliverables. This page tracks submission packaging; the [milestone index](milestones/README.md) owns implementation status. Recorded verification is evidence for specific releases, not a guarantee that every research question succeeds.

| Deliverable | State | Evidence or remaining action |
| --- | --- | --- |
| Public Cloud Run URL | Prior release remains live; candidate release required | The ignored `.cloud-run-url` contains the address. [Read-only release inspection](milestones/deployment/evidence/GRADING_READINESS.md) retains revision `csci599-a2-00011-shg`. Deploy and verify the updated candidate before submission. |
| Source ZIP | Exporter ready; final export follows personal reflection | Commit the finished documents and process log, then run the [README export command](../README.md#submission-archive). `git archive HEAD` excludes uncommitted edits. |
| Architecture | Documented | [architecture.md](architecture.md) covers diagram, state, distinct agent tools, routing dimensions, RAG settings/prompt, and the single-turn state contract. |
| Evaluation | Measured and documented | [evaluation.md](evaluation.md) reports the four RAGAS metrics, fixed questions, retrieval/model/total timing, TTFT, cold/warm samples, provider comparisons, costs, and limits. |
| Personal process log | Uncommitted draft for review | Rylan Wade supplied a 234-word body across all four sections in [PROCESS_LOG.md](../PROCESS_LOG.md). Preserve his text; he must approve/finalize it and commit the approved version before final export. |
| README | Documented | [README.md](../README.md) covers product value, coverage, setup, local operation, provider access, cost estimates, and a deployment recipe using a TA-owned project. |

## Package and submit

1. Review and finalize the existing personal reflection. Describe only tools, decisions, difficulties, verification, and lessons that actually occurred; agent edits do not substitute for Rylan Wade's approval.
2. Commit the final files. Export `artifacts/submission.zip` and its manifest from that commit using the README command.
3. Confirm `SUBMISSION_REVISION.json` inside the ZIP and the external manifest match the intended source commit. Inspect payload hashes, finished process log, architecture, evaluation, README, runtime/evaluation requirements, lockfile, `.env.example`, current corpus chunks/metadata/originals and financial snapshots.
4. Keep `.env`, account login files, private keys, generated indexes, local evidence archives, and `AI_TRANSCRIPT.md` out of the ZIP. The default exporter applies these exclusions.
5. Submit the ZIP and public URL to Brightspace. Confirm its deadline and retain the submission receipt; no Brightspace submission is recorded by this repository.

The source archive includes selected verified corpus inputs and rebuilds only its active Chroma index through the documented setup. The deployed image contains prepared runtime data. Neither deployment nor a saved ZIP completes the Brightspace submission. An inspected candidate ZIP that excludes the uncommitted reflection is not the final submission ZIP.

## Local reproduction evidence

[Archive checks](milestones/deployment/evidence/GRADING_READINESS_ARCHIVE.json) record locked setup outside Git, a genuinely fresh 11,764-chunk build with exact chunk/text/metadata equivalence, archive-owned evaluation revision and reference setup, saved-score arithmetic replay, and a Linux image with 16 successful source/observation/snapshot/calculation/download checks. Runtime hashes match normalized workspace source. The intermediate reproduction uses a prospective source overlay; the final candidate manifest is generated only after the intended implementation commits. No separate TA-owned GCP project or candidate Cloud Run release is created.

| Release/submission action | Current state |
| --- | --- |
| Local implementation, tests and reproduction | Completed; [release-preparation report](milestones/deployment/evidence/GRADING_READINESS.md) records measured checks. |
| Deploy updated service | Still required; current traffic stays on `csci599-a2-00011-shg`. |
| Verify the updated service on Cloud Run | Still required after deployment, including browser streaming, citations, both providers/shared MCP, cancellation and overlapping requests. |
| Finalize personal reflection | Still required; approve the existing 234-word draft and commit it. |
| Generate and inspect final submission ZIP | Still required after reflection approval/commit; the implementation candidate is separate from the submission archive. |
| Submit ZIP plus public URL to Brightspace | Still required; retain the submission receipt. |

## Evaluation boundaries

- The deployed application has measured filing, web, Quant, browser, cancellation, and concurrent-request behavior. Partial and failed answers remain in dated evidence.
- Static RAGAS covers Filings Research. It does not score every supervisor handoff, live-web claim, financial interpretation, or risk classification.
- The portable deployment recipe uses the measured service configuration and standard CLI flags. Provisioning an independent second GCP project has not been performed as part of the documentation review.
- Durable conversation persistence and A2A are not additional missing deliverables: the application is single-turn and satisfies the protocol criterion through shared MCP tools.
