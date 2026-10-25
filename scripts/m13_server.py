"""Loopback evaluation server: observe production calls without changing their results."""

import inspect
import os
import sys
import time
import uuid
from contextlib import aclosing
from pathlib import Path

from fastapi import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
from src import generation

MEASUREMENTS = {}


class TimedIndex:
    def __init__(self, original, record):
        self.original, self.record = original, record

    def __getattr__(self, name):
        target = getattr(self.original, name)
        if name not in {"search", "inspect", "text", "original", "query", "snapshot"} or not callable(target):
            return target

        def measured(*args, **kwargs):
            start = time.perf_counter()
            try:
                return target(*args, **kwargs)
            finally:
                self.record["retrieval"].append({"store": type(self.original).__name__, "method": name,
                                                  "seconds": time.perf_counter() - start})
        return measured


class TimedHandler:
    def __init__(self, original, operations):
        self.original, self.operations = original, operations

    def __getattr__(self, name):
        return getattr(self.original, name)

    def __call__(self, name, arguments):
        start = time.perf_counter()
        try:
            result = self.original(name, arguments)
        except BaseException:
            self.operations.append({"tool": name, "seconds": time.perf_counter() - start})
            raise
        if inspect.isawaitable(result):
            async def finish():
                try:
                    return await result
                finally:
                    self.operations.append({"tool": name, "seconds": time.perf_counter() - start})
            return finish()
        self.operations.append({"tool": name, "seconds": time.perf_counter() - start})
        return result


async def measured_services(request: Request):
    body = await request.json()
    identity = request.headers.get("x-evaluation-id") or uuid.uuid4().hex
    if identity in MEASUREMENTS:
        raise ValueError("Evaluation request IDs must be unique")
    record = {"id": identity, "profile": body.get("generation_profile") or os.getenv("GENERATION_PROFILE", "codex"),
              "retrieval": [], "generation": []}
    MEASUREMENTS[identity] = record

    async def measured_stream(prompt, tools, handler, **kwargs):
        operations = []
        start = time.perf_counter()
        try:
            async with aclosing(generation.stream(prompt, tools, TimedHandler(handler, operations),
                                                   profile=record["profile"], **kwargs)) as stream:
                async for event in stream:
                    yield event
        finally:
            total = time.perf_counter() - start
            tool_seconds = sum(item["seconds"] for item in operations)
            record["generation"].append({"agent": kwargs.get("agent"), "seconds": total,
                                          "tool_seconds": tool_seconds,
                                          "model_wait_seconds": max(0, total - tool_seconds), "tools": operations})

    return main.TurnServices(gateway=main.app.state.gateway,
                             index=TimedIndex(main.app.state.index, record),
                             financials=TimedIndex(main.app.state.financials, record), model_stream=measured_stream)


main.app.dependency_overrides[main.turn_services] = measured_services


@main.app.get("/__evaluation/timing/{identity}")
def timing(identity: str):
    return MEASUREMENTS[identity]


app = main.app

