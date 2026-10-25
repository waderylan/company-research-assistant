# M16 final report (2026-10-24)

Branch `pre-deploy-hardening`, after [M15](../../pre-deploy-hardening/evidence/FINAL_REPORT.md). Basis tags: **measured** (a recorded run), **in code**.

## Steps

| Step | Commit | Gate |
| --- | --- | --- |
| 1 Milestone page and index row | `ea67f8b` | Page and index row present. **Met** |
| 2 Provider ledger | `6f7c0b7` | Constructor, `record`, `try_permit`, `permit`, `release` and `status` never raise on `sqlite3` or `OSError`; fall back to an in-memory record with one warning; generation completes with an unwritable ledger path (test). NVIDIA pacing stays, per the steering update. **Met** |
| 3 Tavily ledger, cache, startup | `21559ce` | `UsageLedger` degrades to memory, the allowlist `ValueError` stays, `LiveGateway` falls back to a temporary cache directory and cache writes are best effort; startup logs the generation profile and the Tavily mode and key presence, not the key; a read-only index directory is copied to `/tmp`. **Met** (tests) |
| 4 Paths and profile default | `90707da` | Dockerfile sets `LIVE_LEDGER`, `LIVE_CACHE`, `PROVIDER_LEDGER` and `QUANT_ARTIFACT_DIR` under `/tmp`; one `default_profile()` serves `/api/runtime`, chat and generation (`api` with `K_SERVICE`, else `codex`); the selector lists only available profiles and shows a message when none is. **Met** (tests) |
| 5 Verify | this commit | Read-only container run below; 396 tests pass; documentation checks pass. **Met** |
| 6 Documents | this commit | Architecture, README and M11 describe per-instance, advisory, non-durable usage records; `/tmp` locations; Codex as an optional local profile. **Met** |

## Read-only container test (measured)

`docker run --read-only --tmpfs /tmp:rw,size=1g --memory 2g -e K_SERVICE=1 --env-file <NEBIUS, NVIDIA, GEMINI, TAVILY keys>` on the image built from this branch; no other mounts (`HostConfig.Binds` is null, `ReadonlyRootfs` is true).

- **Starts:** yes. Startup logs one warning ("research index /app/chroma_index is not writable; using a copy at /tmp/chroma_index") and "startup: generation profile api, Tavily mode live, Tavily key present".
- **`GET /api/runtime`:** profile `api`, policy `m11-v3`, Codex listed as unavailable (the selector hides it).
- **Two live requests (bare bodies):** G12 (Qualcomm risk summary, filing RAG) returned a cited answer in 20.5 s for $0.0065 with a Gemini review; G13 (NVIDIA export-control official-update check) returned in 24.7 s for $0.0056, with Filings Research calling `tavily_search` (2 estimated credits) and a Gemini review.
- **Write errors:** none from the application. The only extra log line is an onnxruntime warning, "Failed to persist telemetry device ID; using an in-memory identifier", a benign telemetry write that falls back to memory.
- **Runtime files:** under `/tmp` only (`chroma_index`, `live/`, `providers/`); resident memory peaked at 412 MB (container usage 581 MiB including the tmpfs copy of the index).
- **Image inspection:** no `.env*`, `usage.sqlite3` or token file anywhere outside the venv; `/app/artifacts` and `/tmp` are empty; no `tvly-`, `nvapi-` or `AIza` string under `/app`; `Config.Env` has no provider key.

## Already done by M15 (verified, not redone)

`ENV GENERATION_PROFILE=api` in the Dockerfile; the Codex modules were not removed (`request_connections` and `register_close` stay for cleanup); NVIDIA pacing stays.

## Known limits and skipped items

- A read-only root is stricter than Cloud Run's writable in-memory file system; the copied index counts toward memory there as well (about 255 MB), so keep 2 GiB.
- The `/tmp` snapshot cache is per instance: a repeated Tavily query on another instance spends credits again, and an inspection link works only on the instance that created it (M14 verifies).
- The Quant artifact folder is not pruned and grows with distinct results on a long-lived instance.
- Tavily spend: the two live requests brought the job's estimated total to about 98 of 100 credits ([USAGE](../../pre-deploy-hardening/evidence/USAGE.md)).
