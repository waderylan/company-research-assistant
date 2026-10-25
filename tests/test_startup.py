"""Cold UI responsiveness, shared initialization, disconnects and recovery."""

import asyncio
import json
import threading
from types import SimpleNamespace

import httpx
import pytest

import main


@pytest.mark.asyncio
async def test_page_and_metadata_respond_during_shared_warmup(monkeypatch, tmp_path):
    entered, release = threading.Event(), threading.Event()
    calls = []
    documents = [{"document_id": "amd", "company": "AMD", "fiscal_year": 2025, "status": "verified"}]
    (tmp_path / "manifest.json").write_text(json.dumps({"documents": documents}))
    monkeypatch.setenv("SOURCE_CORPUS", str(tmp_path))

    def build():
        calls.append(1)
        entered.set()
        assert release.wait(5), "fixture did not release initialization"
        return {"index": SimpleNamespace(coverage=lambda: {"AMD": [2025]}), "gateway": None}

    monkeypatch.setattr(main, "build_services", build)
    async with main.lifespan(main.app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://fixture") as client:
            waiting = [asyncio.create_task(client.post("/api/startup")) for _ in range(4)]
            try:
                assert await asyncio.to_thread(entered.wait, 2)
                responses = await asyncio.wait_for(asyncio.gather(*[
                    client.get(path) for path in ("/", "/static/agent-activity.js", "/api/runtime", "/api/coverage")
                ]), 2)
                assert all(response.status_code == 200 for response in responses)
                assert responses[-1].json() == {"AMD": [2025]}
                assert (await client.get("/api/startup")).json()["status"] == "loading"
                waiting[0].cancel()
                with pytest.raises(asyncio.CancelledError):
                    await waiting[0]
                release.set()
                ready = await asyncio.gather(*waiting[1:])
                assert all(response.json()["status"] == "ready" for response in ready)
                assert len(calls) == 1
            finally:
                release.set()


@pytest.mark.asyncio
async def test_failed_startup_is_visible_and_a_later_request_can_retry(monkeypatch):
    calls = []

    def build():
        calls.append(1)
        if len(calls) == 1:
            raise OSError("internal detail must not reach the response")
        return {"index": SimpleNamespace(coverage=lambda: {"AMD": [2025]}), "gateway": None}

    monkeypatch.setattr(main, "build_services", build)
    async with main.lifespan(main.app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://fixture") as client:
            failed = await client.post("/api/startup")
            assert failed.status_code == 503 and failed.headers["retry-after"] == "2"
            assert "internal detail" not in failed.text
            assert (await client.get("/")).status_code == 200
            assert (await client.get("/api/startup")).json()["status"] == "failed"
            main.app.state.startup.failed_at -= 3
            recovered = await client.post("/api/startup")
            assert recovered.json()["status"] == "ready" and recovered.json()["attempts"] == 2


@pytest.mark.asyncio
async def test_cancelled_cold_chat_does_not_cancel_another_chat(monkeypatch):
    entered, release = threading.Event(), threading.Event()
    calls = []

    def build():
        calls.append(1)
        entered.set()
        assert release.wait(5)
        return {"index": SimpleNamespace(coverage=lambda: {"AMD": [2025]}), "gateway": None}

    async def events(*args, **kwargs):
        yield {"type": "token", "data": "Ready answer"}
        yield {"type": "complete", "data": {"status": "completed"}}

    monkeypatch.setattr(main, "build_services", build)
    monkeypatch.setattr(main, "events", events)
    async with main.lifespan(main.app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://fixture") as client:
            first = asyncio.create_task(client.post("/api/chat", json={"question": "hello"}))
            try:
                assert await asyncio.to_thread(entered.wait, 2)
                second = asyncio.create_task(client.post("/api/chat", json={"question": "hello again"}))
                first.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await first
                release.set()
                response = await second
                assert response.status_code == 200 and "Ready answer" in response.text
                assert response.text.index("event: startup") < response.text.index("event: token")
                assert len(calls) == 1
            finally:
                release.set()


@pytest.mark.asyncio
async def test_cold_chat_initialization_error_has_terminal_sse(monkeypatch):
    def build():
        raise ValueError("broken internal configuration")
    monkeypatch.setattr(main, "build_services", build)
    async with main.lifespan(main.app):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://fixture") as client:
            response = await client.post("/api/chat", json={"question": "hello"})
            assert response.status_code == 200
            assert "event: error" in response.text and '"status": "failed"' in response.text
            assert "broken internal configuration" not in response.text
