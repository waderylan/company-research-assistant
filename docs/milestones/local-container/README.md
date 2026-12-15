# M4 — Local container

Owner: Rylan Wade.

The original M4 verification covers the mounted local Codex profile at commit `66e5517`: a digest-pinned Python 3.13 image, UID 10001, injected `PORT`, read-only source/model mounts, and a separate writable index. An authenticated host bridge owns local Codex app-server children; container users do not receive the CLI login. The current standard image instead bakes prepared data and the model into the image and defaults to API generation; the [README](../../../COURSEWORK.md#container-image-and-cloud-run) owns that deployment path.

## Runtime boundary

- The host bridge authenticates each connection with a token file, starts a separate CLI child, and cleans it up on disconnect. It is a trusted local development bridge, not a public generation service.
- The image has no Codex executable, CLI credential home, or application `.env`. A fresh writable Chroma copy protects the native index; source bodies and model cache are mounted read-only.
- The app streams cited SSE through FastAPI on the injected `PORT`. Request cancellation, ASGI send failure, timeout, and unavailable-model paths close or report the owned work.

Run with Docker Desktop's Linux engine, an authenticated host Codex CLI, collected sources, and an ingested index:

```powershell
uv run --locked python scripts/demo_container.py
```

The demonstration checks startup, assets, non-root identity, absent credentials, cited SSE, source inspection, Chromium interaction, model rejection, and cancellation. The original acceptance has 22 passing focused tests. Local timing and resource snapshots are exploratory, not cloud measurements.

Verified milestone commit: `66e5517`. [Container](evidence/M4_CONTAINER_RESULTS.json) and [browser](evidence/M4_BROWSER_RESULTS.json) retain the run.

After changing dependencies, index content, mounts, or streaming/cancellation, repeat the relevant container checks. [M14](../deployment/README.md) records hosted providers without the bridge, the self-contained image, public startup, and concurrent requests. M4 measurements below retain the original mounted-profile basis.
