# P4 self-contained image (2026-10-24)

Measured on the locally built image `hw2-m15` (Docker 28.5.1, `docker run --memory 1g`, only `--env-file` variables, no volume mounts, `REVIEW_PROVIDER=nebius` so no Gemini spend).

| Item | Result |
| --- | --- |
| Image size | 1.76 GB (index 255 MB, corpus 124 MB, financials 17 MB, MiniLM model 88 MB, venv and app the rest) |
| Runtime data in the image | `chroma_index/` (active collection, 11,764 chunks, 46 documents), prepared and original filings, SEC financial snapshots, ONNX model at `~/.cache/chroma/onnx_models/all-MiniLM-L6-v2` |
| Left out | `data/corpus/runs`, `data/financials/runs` (collection logs, 102 MB), `.env`, keys, tests, scripts, docs |
| Probe 5 (filing RAG) and probe 7 (Tavily news) | both HTTP 200 with cited answers from the mount-free container |
| Resident memory after RAG queries | VmRSS 437 MB peak after one RAG query; 615 MiB container usage after a RAG query plus a Tavily news turn (unpruned index) |
| Writable layer at startup | 214 MB: Chroma opens `chroma.sqlite3` read/write, so the whole 213 MB file is copied up. It was 352 MB before the image index was pruned to the active collection and set to WAL mode. Cloud Run's file system is in memory, so this counts toward memory: use 2 GiB, not 1 GiB, until M14 measures it on Cloud Run |
| Secrets | image `Config.Env` holds no provider key (`GPG_KEY` is the base image's public Python release-signing key ID); no `.env*` file and no `tvly-`/`nvapi-`/`AIza` string under `/app` |

Runtime writes: `chroma_index/` (SQLite WAL), `artifacts/providers/usage.sqlite3`, `artifacts/live/{cache,usage.sqlite3}`, `artifacts/quant`, `~/.cache/Microsoft/.../onnxruntime.db`. All are under `/app` or the home directory owned by `appuser`.

The index in the image was reduced to the active collection with `Collection delete` for two stale collections plus `VACUUM`, then `PRAGMA journal_mode=wal`; a fresh `research.py ingest` produces the same single collection. Build requires the generated `chroma_index/`, `data/corpus/` and `data/financials/` to exist (README ingest steps).
