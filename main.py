"""Local public-company research and financial analysis API with streamed answers."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import tempfile
import time
import shutil
from pathlib import Path
from contextlib import aclosing, asynccontextmanager, suppress

import anyio
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dataclasses import dataclass
from collections.abc import Callable, AsyncIterator
from functools import partial
from typing import TYPE_CHECKING

from src.codex_transport import request_connections
from src.financial_data import FinancialStore, FINANCIALS
from src.analysis_artifacts import ArtifactStore
from src.source_collection import DEFAULT_OUTPUT, ROOT
from src.source_collection import digest
from src.generation_context import GenerationProfile, default_profile
from src.request_routing import mentioned_companies, mentioned_years
from src.index_metadata import read_manifest, coverage as metadata_coverage
from src.startup import ResearchStartup, StartupError

if TYPE_CHECKING:
    from src.research_index import ResearchIndex
    from src.live_mcp import LiveGateway

INDEX = ROOT / "chroma_index"

load_dotenv()
log = logging.getLogger("uvicorn.error")


def log_turn(kind, **fields):
    """One JSON line per turn on stdout, which Cloud Logging stores; REQUEST_LOG=off disables it."""
    if os.getenv("REQUEST_LOG", "on") != "off":
        print(json.dumps({"event": kind, **fields}, ensure_ascii=True), flush=True)


def infer_scope(question, companies, years, coverage):
    """Fill omitted companies/years from the question and index coverage.

    Years default to the latest fiscal year every selected company covers, so a
    bare request never pairs a company with a year the index lacks.
    """
    inferred = []
    if not companies:
        companies = [c for c in mentioned_companies(question) if c in coverage] or list(coverage)
        inferred.append("companies")
    if not years:
        common = set.intersection(*(set(coverage.get(c, [])) for c in companies)) or set().union(*(set(coverage.get(c, [])) for c in companies))
        # Only years every selected company covers; a year about an outside company or an uncovered year falls back to the latest common one.
        years = sorted(y for y in mentioned_years(question) if all(y in coverage.get(c, []) for c in companies))[:2] or [max(common, default=0)]
        inferred.append("years")
    return companies, years, inferred


def writable_index(path):
    """Chroma opens its SQLite index read/write. On a read-only file system, copy it to a temporary directory once."""
    try:
        with tempfile.NamedTemporaryFile(dir=path):
            return path
    except OSError as error:
        copy = Path(tempfile.gettempdir()) / "chroma_index"
        if not copy.exists():
            shutil.copytree(path, copy)
        log.warning("research index %s is not writable (%s); using a copy at %s", path, type(error).__name__, copy)
        return copy


async def events(*args, **kwargs):
    from src.research_workflow import events as run
    async with aclosing(run(*args, **kwargs)) as stream:
        async for event in stream:
            yield event


async def generation_stream(*args, **kwargs):
    from src.generation import stream as run
    async with aclosing(run(*args, **kwargs)) as stream:
        async for event in stream:
            yield event


def build_services():
    from src.research_index import ResearchIndex
    from src.live_mcp import LiveGateway
    # Prime the same workflow/provider imports that previously blocked app startup.
    from src import research_workflow, generation

    index = ResearchIndex(
        (ROOT / os.getenv("SOURCE_CORPUS", str(DEFAULT_OUTPUT))).resolve(),
        writable_index((ROOT / os.getenv("RESEARCH_INDEX_DIR", str(INDEX))).resolve()),
    )
    index.collection()  # Check the active fingerprint before announcing readiness.
    gateway = LiveGateway()
    log.info("research services: generation profile %s, Tavily mode %s, Tavily key %s", default_profile(), gateway.mode,
             "present" if os.getenv("TAVILY_API_KEY") else "missing")
    return {"index": index, "gateway": gateway}


@asynccontextmanager
async def lifespan(app):
    app.state.index = None
    app.state.gateway = None
    app.state.startup = ResearchStartup(app, build_services)
    app.state.turns = asyncio.Semaphore(2)
    app.state.financials = FinancialStore(
        (ROOT / os.getenv("FINANCIAL_DATA_DIR", str(FINANCIALS))).resolve()
    )
    app.state.artifacts = ArtifactStore()
    try:
        yield
    finally:
        task = app.state.startup.task
        if task is not None and not task.done():
            with suppress(StartupError):
                await asyncio.shield(task)
        app.state.startup = None


async def ready_runtime():
    startup = getattr(app.state, "startup", None)
    if startup is not None:
        try:
            await startup.ensure()
        except StartupError as error:
            raise HTTPException(503, str(error), headers={"Retry-After": "2"}) from None


app = FastAPI(title="Public-Company Research Assistant", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "web"), name="static")


@app.get("/api/startup")
def startup_status():
    return app.state.startup.status()


@app.post("/api/startup", dependencies=[Depends(ready_runtime)])
def prepare_research():
    return app.state.startup.status()


@app.get("/api/runtime")
def runtime_profile():
    from src import provider_models, provider_policy
    # Codex uses a local subscription login; hosted generation runs anywhere with keys.
    local = not os.getenv("K_SERVICE")
    hosted_label = "Hosted (NVIDIA + Nebius"
    if os.getenv("GEMINI_API_KEY") and os.getenv("REVIEW_PROVIDER", "gemini") != "nebius":
        hosted_label += " + Gemini review"
    hosted_label += ")"
    return {"generation_profile": default_profile(),
            "profiles": [{"id": "codex", "label": "Codex", "available": local and bool(os.getenv("CODEX_BRIDGE_URL") or shutil.which("codex"))},
                         {"id": "api", "label": hosted_label,
                          "available": all(os.getenv(p + "_API_KEY") for p in ("NVIDIA", "NEBIUS"))}],
            "policy": provider_policy.POLICY,
            "models": list(provider_models.LIMITS),
            "provider_coordination": "local rate pacing and usage record"}


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    companies: list[str] | None = Field(default=None, min_length=1, max_length=4)
    years: list[int] | None = Field(default=None, min_length=1, max_length=2)
    generation_profile: GenerationProfile | None = None


@dataclass(frozen=True)
class TurnServices:
    """Request-local service injection for controlled application acceptance."""

    gateway: LiveGateway | None = None
    worker_overrides: dict | None = None
    index: ResearchIndex | None = None
    financials: FinancialStore | None = None
    model_stream: Callable[..., AsyncIterator[dict]] | None = None


def turn_services(request: Request):
    return TurnServices(gateway=getattr(request.app.state, "gateway", None))


class ClosingStreamingResponse(StreamingResponse):
    """ASGI 2.4 send errors must also close a generator suspended at yield."""

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            with anyio.CancelScope(shield=True):
                await self.body_iterator.aclose()


@app.get("/")
def home():
    return FileResponse(ROOT / "web/index.html")


@app.get("/api/coverage")
def coverage():
    index = getattr(app.state, "index", None)
    if index is not None:
        return index.coverage()
    documents, _ = read_manifest((ROOT / os.getenv("SOURCE_CORPUS", str(DEFAULT_OUTPUT))).resolve())
    return metadata_coverage(documents)


@app.get("/api/documents")
def available_documents():
    from src.index_metadata import document_summary
    try:
        return document_summary((ROOT / os.getenv("SOURCE_CORPUS", str(DEFAULT_OUTPUT))).resolve(),
                                (ROOT / os.getenv("RESEARCH_INDEX_DIR", str(INDEX))).resolve())
    except (OSError, ValueError, KeyError) as error:
        raise HTTPException(503, "Prepare corpus metadata and a matching index before showing document totals") from error


@app.get("/api/sources/{chunk_id}", dependencies=[Depends(ready_runtime)])
def source(chunk_id: str):
    try:
        return app.state.index.inspect(chunk_id)
    except (KeyError, ValueError, FileNotFoundError) as error:
        raise HTTPException(404, str(error)) from error


@app.get("/api/originals/{document_id}", dependencies=[Depends(ready_runtime)])
def original(document_id: str):
    document = app.state.index.documents.get(document_id)
    if not document:
        raise HTTPException(404, "Document is outside collected coverage")
    path = (app.state.index.corpus / document["body"]["path"]).resolve()
    if not path.is_relative_to(app.state.index.corpus.resolve()) or not path.is_file():
        raise HTTPException(404, "Original body unavailable")
    if digest(path.read_bytes()) != document["body"]["sha256"]:
        raise HTTPException(409, "Original body checksum mismatch")
    return FileResponse(
        path,
        filename=document_id + path.suffix,
        media_type="application/pdf"
        if path.suffix == ".pdf"
        else "application/octet-stream",
    )


@app.get("/api/risks/{document_id}", dependencies=[Depends(ready_runtime)])
def risk_source(document_id: str, start: int, end: int):
    from src.risk_summary import inspect_span

    try:
        return inspect_span(app.state.index, document_id, start, end)
    except (KeyError, ValueError, FileNotFoundError) as error:
        raise HTTPException(404, str(error)) from error


@app.get("/api/live/{snapshot_id}", dependencies=[Depends(ready_runtime)])
def live_source(snapshot_id: str):
    try:
        return {"kind": "live_source", **app.state.gateway.inspect(snapshot_id)}
    except (KeyError, ValueError, FileNotFoundError):
        raise HTTPException(404, "Live snapshot unavailable") from None


@app.get("/api/financial/observations/{observation_id}", dependencies=[Depends(ready_runtime)])
def financial_observation(observation_id: str):
    try:
        row = app.state.financials.inspect(observation_id)
        document = app.state.index.documents.get(row["document_id"], {})
        return {
            **row,
            "original_url": f"/api/originals/{row['document_id']}",
            "retrieval_url": document.get("body", {}).get("retrieval_url"),
            "snapshot_url": f"/api/financial/snapshots/{row['snapshot_sha256']}",
        }
    except (KeyError, ValueError, FileNotFoundError) as error:
        raise HTTPException(404, str(error)) from error


@app.get("/api/financial/snapshots/{sha256}", dependencies=[Depends(ready_runtime)])
def financial_snapshot(sha256: str):
    try:
        return FileResponse(
            app.state.financials.snapshot(sha256),
            media_type="application/json",
            filename=f"sec-companyfacts-{sha256}.json",
        )
    except (KeyError, ValueError, FileNotFoundError) as error:
        raise HTTPException(404, str(error)) from error


@app.get("/api/analysis/{identity}/calculations/{source_id}", dependencies=[Depends(ready_runtime)])
def calculation(identity: str, source_id: str):
    try:
        return app.state.artifacts.calculation(identity, source_id)
    except (KeyError, ValueError, FileNotFoundError) as error:
        raise HTTPException(404, str(error)) from error


@app.get("/api/analysis/{identity}/files/{name}", dependencies=[Depends(ready_runtime)])
def analysis_file(identity: str, name: str):
    try:
        path = app.state.artifacts.file(identity, name)
    except (KeyError, ValueError, FileNotFoundError) as error:
        raise HTTPException(404, str(error)) from error
    media_type = {
        "chart.png": "image/png",
        "table.csv": "text/csv",
        "analysis.py": "text/plain",
        "bundle.json": "application/json",
    }[name]
    return FileResponse(
        path, media_type=media_type, filename=None if name == "chart.png" else name
    )


@app.get("/api/analysis/{identity}/observations/{source_id}", dependencies=[Depends(ready_runtime)])
def analysis_observation(identity: str, source_id: str):
    try:
        bundle = app.state.artifacts.load(identity)
        return app.state.artifacts.observation_source(
            identity, bundle["sources"][source_id]
        )
    except (KeyError, ValueError, FileNotFoundError) as error:
        raise HTTPException(404, str(error)) from error


@app.get("/api/analysis/{identity}/snapshots/{sha256}", dependencies=[Depends(ready_runtime)])
def analysis_snapshot(identity: str, sha256: str):
    try:
        bundle = app.state.artifacts.load(identity)
        allowed = {
            s["snapshot_sha256"]
            for s in bundle["sources"].values()
            if s.get("snapshot_sha256")
        }
        path = app.state.financials.snapshot(sha256, allowed=allowed)
        return FileResponse(
            path,
            media_type="application/json",
            filename=f"sec-companyfacts-{sha256}.json",
        )
    except (KeyError, ValueError, FileNotFoundError) as error:
        raise HTTPException(404, str(error)) from error


@app.post("/api/chat")
async def chat(
    question: Question,
    request: Request,
    services: TurnServices = Depends(turn_services),
):
    selected_profile = question.generation_profile or default_profile()
    if selected_profile == "codex" and os.getenv("K_SERVICE"):
        raise HTTPException(400, "Codex subscription generation is local only")
    model_stream = services.model_stream or partial(generation_stream, profile=selected_profile)
    turn_id = os.urandom(4).hex()

    async def response():
        queue = asyncio.Queue(maxsize=128)
        closers = []

        async def produce():
            with request_connections(closers):
                try:
                    await produce_owned()
                except StartupError as error:
                    await queue.put({"type": "error", "data": str(error)})
                    await queue.put({"type": "complete", "data": {"status": "failed", "verified_citations": False}})
                    await queue.put(None)

        async def produce_owned():
            startup = getattr(app.state, "startup", None)
            if services.index is None and startup is not None:
                if startup.status()["status"] != "ready":
                    await queue.put({"type": "startup", "data": {"status": "loading", "message": "Preparing research engine…"}})
                await startup.ensure()
                await queue.put({"type": "startup", "data": {"status": "ready"}})
            index = services.index or app.state.index
            companies, years, inferred = infer_scope(question.question, question.companies, question.years, index.coverage())
            log_turn("chat_request", turn=turn_id, question=question.question, companies=companies, years=years, profile=selected_profile)
            async with app.state.turns:
                started = time.monotonic()
                final, tokens, failures = None, [], []
                if inferred:
                    await queue.put({"type": "trace", "data": {"agent": "Supervisor", "node": "scope_inference", "inferred": inferred, "companies": companies, "years": years,
                                     "reason": "Request omitted " + " and ".join(inferred) + "; filled from the question and index coverage"}})
                async with aclosing(
                    events(
                        index,
                        question.question.strip(),
                        list(dict.fromkeys(companies)),
                        list(dict.fromkeys(years)),
                        gateway=services.gateway or getattr(app.state, "gateway", None),
                        worker_overrides=services.worker_overrides,
                        model_stream=model_stream,
                        scope_inferred="companies" in inferred,
                        years_inferred="years" in inferred,
                        **(
                            {"financials": services.financials or app.state.financials}
                            if services.financials is not None or app.state.financials.path.exists()
                            else {}
                        ),
                    )
                ) as stream:
                    async for event in stream:
                        if event["type"] == "activity":
                            event = {**event, "data": {**event["data"], "elapsed_ms": round((time.monotonic() - started) * 1000)}}
                        elif event["type"] == "answer":
                            final = event["data"]
                        elif event["type"] == "token":
                            tokens.append(event["data"])
                        elif event["type"] == "error":
                            failures.append(event["data"])
                        await queue.put(event)
                log_turn("chat_response", turn=turn_id, elapsed_ms=round((time.monotonic() - started) * 1000),
                         answer=(final if isinstance(final, str) else "".join(tokens))[:6000], errors=failures)
            await queue.put(None)

        task = asyncio.create_task(produce())
        try:
            # StreamingResponse owns ASGI disconnect reception. Competing reads here
            # can consume the notification before its cancellation listener sees it.
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=0.5)
                except TimeoutError:
                    if task.done():
                        await task
                        break
                    yield ": keep-alive\n\n"
                    continue
                if event is None:
                    break
                yield f"event: {event['type']}\ndata: {json.dumps(event['data'])}\n\n"
        finally:
            # Close external work before awaiting graph unwinding/cancellation.
            for close in list(closers):
                close()
            # ASGI cancellation must not interrupt cancellation of graph-owned tasks.
            with anyio.CancelScope(shield=True):
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    return ClosingStreamingResponse(
        response(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
