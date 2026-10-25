"""Temporary Cloud Run measurement entry point; product modules remain unchanged.

Select only during M14 measurements. The normal main:app entry point has no M14 routes.
"""

import hashlib
import os
import resource
import time
from contextlib import aclosing
from pathlib import Path

from fastapi import Depends
import main
from main import app, Question
from src.generation import stream as generation_stream
from src.live_mcp import UsageLedger
from src.provider_limits import ProviderLedger
from src.research_workflow import research_turn
from src.source_collection import ROOT


async def ready_runtime():
    # Earlier measurement images initialize eagerly; newer images expose the gate.
    gate = getattr(main, "ready_runtime", None)
    if gate is not None:
        await gate()


@app.get("/_m14/runtime", dependencies=[Depends(ready_runtime)])
def measurements():
    def number(path):
        try:
            return int(Path(path).read_text().strip())
        except (ValueError, OSError):
            return None

    index = app.state.index
    return {"revision": os.getenv("K_REVISION"), "corpus_fingerprint": index.fingerprint,
            "index_copy_in_tmp": Path("/tmp/chroma_index").exists(),
            "rss_peak_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
            "process_status": [line for line in Path("/proc/self/status").read_text().splitlines() if line.startswith(("VmRSS:", "VmHWM:"))],
            "cgroup_memory_bytes": number("/sys/fs/cgroup/memory.current"),
            "cgroup_memory_peak_bytes": number("/sys/fs/cgroup/memory.peak"),
            "index_files": {str(p.relative_to(ROOT)): p.stat().st_size for p in (ROOT / "chroma_index").glob("*.sqlite3*")},
            "runtime_hashes": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for folder, pattern in (("src", "*.py"), ("prompts", "*.md"))
                               for p in sorted((ROOT / folder).glob(pattern))},
            "providers": ProviderLedger().status(), "tavily": UsageLedger().snapshot()}


@app.post("/_m14/research", dependencies=[Depends(ready_runtime)])
async def static_research(question: Question):
    if not question.companies or not question.years:
        from fastapi import HTTPException
        raise HTTPException(422, "Measurement requires explicit company and year scope")
    events, operations, model_seconds, tool_seconds = [], [], [], []
    first = None
    started = time.monotonic()

    class TimedIndex:
        def __getattr__(self, name):
            return getattr(app.state.index, name)

        def timed(self, name, *args, **kwargs):
            began = time.monotonic()
            try:
                return getattr(app.state.index, name)(*args, **kwargs)
            finally:
                operations.append({"operation": name, "seconds": time.monotonic() - began})

        def search(self, *args, **kwargs):
            return self.timed("search", *args, **kwargs)

        def inspect(self, *args, **kwargs):
            return self.timed("inspect", *args, **kwargs)

    def emit(event):
        nonlocal first
        if event["type"] == "token" and first is None:
            first = time.monotonic() - started
        events.append(event)

    async def measured_stream(prompt, tools, handler, **kwargs):
        class TimedHandler:
            def __getattr__(self, name):
                return getattr(handler, name)

            def __call__(self, name, args):
                began = time.monotonic()
                try:
                    return handler(name, args)
                finally:
                    tool_seconds.append(time.monotonic() - began)

        began = time.monotonic()
        try:
            async with aclosing(generation_stream(prompt, tools, TimedHandler(), profile="api", **kwargs)) as stream:
                async for event in stream:
                    yield event
        finally:
            model_seconds.append(time.monotonic() - began)

    async with app.state.turns:
        # Identical direct-worker state to scripts/ragas_support.capture_case.
        # In particular, no live_check, reference, expected fact or web tool is supplied.
        state = {"question": question.question, "companies": question.companies, "years": question.years}
        result = await research_turn(TimedIndex(), state, emit, model_stream=measured_stream)
    return {**state, "result": result, "events": events, "retrieval_operations": operations,
            "timing": {"total_seconds": round(time.monotonic() - started, 3),
                       "answer_token_ttft_seconds": round(first, 3) if first is not None else None,
                       "retrieval_seconds": round(sum(o["seconds"] for o in operations), 3),
                       "model_stream_seconds_including_tools": round(sum(model_seconds), 3),
                       "model_wait_seconds_excluding_tools": round(sum(model_seconds) - sum(tool_seconds), 3),
                       "tool_handler_seconds": round(sum(tool_seconds), 3)}}
