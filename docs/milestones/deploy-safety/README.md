# M16 — Deploy-safety cleanup

Owner: Rylan Wade. The [milestone index](../README.md) owns status and order. This records local deploy-safety verification after [M15](../pre-deploy-hardening/README.md) and before [M14](../deployment/README.md). Cloud Run's writable container storage is per instance and ephemeral; the image contains prepared data and receives credentials through runtime configuration.

## Outcome

- A usage-ledger or cache write error never stops startup, a search or a generation call.
- Ledgers, live snapshots, and Quant output sit under `/tmp`; the local image also starts with a read-only root file system. A writable production index is used in place, with a temporary-copy fallback when unwritable.
- One function chooses the default generation profile: `api` on Cloud Run, `codex` locally.
- The model selector lists only profiles the server reports as available.

## Scope

- `ProviderLedger` and the Tavily `UsageLedger` fall back to an in-memory record with one warning line on a `sqlite3` or `OSError`; the allowlist `ValueError` for disallowed Tavily tools stays.
- `LiveGateway` falls back to a temporary directory when its cache directory is unwritable; startup logs the Tavily mode without the key.
- NVIDIA pacing stays; with an in-memory ledger it paces within the instance.
- The Chroma index is copied to a temporary directory when its directory is read-only.
- The Dockerfile sets `LIVE_LEDGER`, `LIVE_CACHE`, `PROVIDER_LEDGER` and `QUANT_ARTIFACT_DIR` under `/tmp`.
- Codex stays a dormant local profile; its modules remain because cleanup shares them.

## Out of scope

Cloud Run deployment, durable state, new agents and model calls, and `PROCESS_LOG.md`.

## Recorded acceptance

1. Tests cover ledger failure during startup and generation, the profile default with and without `K_SERVICE`, and the selector's available-only list.
2. The built image runs with `--read-only`, a `/tmp` tmpfs, `K_SERVICE=1` and only provider environment variables: it starts, `/api/runtime` reports `api` without Codex, and one filing question and one current-events question are answered with no write errors.
3. The image holds no `.env`, key or ledger file; the full suite and the [AGENTS.md](../../../AGENTS.md) documentation checks pass.

Evidence: [FINAL_REPORT](evidence/FINAL_REPORT.md).
