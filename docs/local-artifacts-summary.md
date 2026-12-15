# Local artifacts summary

`artifacts/` held ignored local run output. It was removed on 2026-11-28 to free disk space. This page records what it contained, measured before removal. Git did not track any of it.

At removal it held 33,260 files, 10,244,427,410 bytes (9.54 GiB).

## What used the space

- Chroma index copies across test folders: about 5 GiB. The repository's own `chroma_index/` is outside `artifacts/` and was not removed.
- Six `m15/submission-*.zip` snapshots: about 190 MiB each.
- One virtual environment, `m15/clean-round2-fixed/.venv`: 784 MiB.
- JSON results, logs, screenshots, helper scripts and smaller archives: the remainder.

## Folders

Sizes are in MiB. Dates are file modification dates.

| Folder | Size | Files | Dates | Contents |
| --- | ---: | ---: | --- | --- |
| `m15` | 5408.3 | 26067 | to 10-24 | Pre-deploy hardening: blind probe rounds, five clean copies with indexes, submission ZIPs |
| `worker-latency-20261027-b0189bc9` | 950.5 | 1047 | to 10-27 | Latency baseline source, benchmark scripts, local index, logs |
| `read-only-review-20261027-c6743083` | 859.9 | 1783 | to 10-27 | Review inspections, archive audits, index copy, test temp files |
| `local-container` | 617.5 | 32 | 10-13 to 10-15 | Container indexes, build and bridge logs |
| `correctness-fix-42c6308e` | 548.7 | 231 | to 10-27 | Correctness-fix API and browser captures, index |
| `m13` | 394.9 | 58 | to 10-22 | Native, browser and cancellation results, container index |
| `sequence-container` | 386.3 | 22 | to 10-20 | Container index and runtime files |
| `worktree-cleanup` | 190.0 | 18 | 10-22 to 10-25 | Records and evidence archives from removed worktrees |
| `grading-readiness` | 60.2 | 151 | 10-26 to 10-27 | Question captures, archive checks, candidate ZIPs |
| `providers` | 43.2 | 107 | to 10-30 | Provider comparison runs and usage ledger |
| `m12` | 41.9 | 41 | 10-22 | Risk live-check API and browser results |
| `agent-reliability` | 30.9 | 122 | 10-15 to 10-25 | Baseline and candidate captures |
| `live` | 28.2 | 965 | 10-19 to 10-26 | Live-search cache and usage ledger |
| `submission-refresh-e9332e0-20261027` | 27.8 | 3 | 10-27 | Previous submission ZIP, manifest, export log |
| `quant` | 18.0 | 1380 | 10-15 to 10-26 | Quant analysis exports |
| `twelvedata-mcp` | 12.3 | 75 | from 10-16 | Clone of `github.com/twelvedata/mcp` at `d139a77` |
| `pm-exploration` | 11.3 | 102 | 10-15 | Exploratory question runs |
| `nvda-fy2024-corpus` | 5.7 | 19 | 10-15 | NVIDIA collection run: 5 of 5 targets verified, extractor `m2-v1` |

The rest comprised smaller folders (release, deployment, evaluation, market-data and documentation checks) and 344 loose files, mostly review, usefulness, milestone and container-check output.

## Usage ledgers

These are totals from the local ledgers, not provider billing. Provider dashboards are authoritative. New runs start new ledgers without this history.

`providers/usage.sqlite3`, `usage` table, 2026-10-20 to 2026-10-30:

| Provider | Calls | Recorded cost (USD) |
| --- | ---: | ---: |
| Nebius | 502 | 1.64 |
| Gemini | 13 | 0.07 |
| NVIDIA | 95 | 0.00 |

`live/usage.sqlite3`, 2026-10-19 to 2026-10-27:

| Tool | Returned calls | Rate-limited calls | Recorded credits |
| --- | ---: | ---: | ---: |
| `tavily_search` | 288 | 6 | 588 |
| `tavily_extract` | 198 | 3 | 402 |

## Last exported submission archive

| Field | Value |
| --- | --- |
| File | `artifacts/submission.zip`, 29,251,144 bytes |
| SHA-256 | `e2f336d8a0251311be1d4d62fe95b6bb6127a78efe9a41cb41a888cb55ec88ef` |
| Git revision | `72f405e9ccc1d22baf4565205c2995c2712a4d71` |
| Created | 2026-10-28T02:38:23+00:00 |
| Files | 582 |

The [README export command](../COURSEWORK.md#submission-archive) creates a new archive. A byte-identical rebuild has not been checked.

## Removed worktree evidence

| Worktree | Branch | Head | Files recorded |
| --- | --- | --- | ---: |
| `hw2-deploy` | `startup-ui-first` | `6137396` | 285 |
| `hw2-pre-deploy` | `pre-deploy-hardening` | `06b44ff` | 188 |
| `hw2-ragas` | `eval/ragas` | `ba193b7` | 653 |
| `hw2-ui-clarity` | `agent-progress-and-answer-review` | `ed588bd` | 76 |
| `hw2-request-logging` | `request-logging` | `36a2400` | 0 |
| `m13-integration` | `integrate/m13` | `8a5ce3f` | 1 |
| `push-ui-only-934fee5` | detached | `1df22b7` | 0 |

The transcripts saved from `hw2-deploy` and `hw2-pre-deploy` have five entries absent from the root `AI_TRANSCRIPT.md`. Local copies are in the ignored `.codex-tmp/preserved-transcripts/` folder.

## Effect on other pages

Paths under `artifacts/` in dated evidence and the [submission checklist](submission.md) refer to files that no longer exist locally, including the raw output cited by the [correctness evidence](milestones/deployment/evidence/CORRECTNESS_2026-10-27.md). Tracked evidence is unchanged. Commands that write to `artifacts/` remain documented as before.
