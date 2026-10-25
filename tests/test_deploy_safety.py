"""Ledger and cache failures never stop startup, search or generation; profile defaults and the selector follow the server."""

import json
import logging

import httpx
import pytest

from src import generation, provider_client
from src.generation_context import default_profile
from src.live_mcp import LiveGateway, UsageLedger
from src.provider_limits import ProviderLedger
from tests.test_markdown import page  # noqa: F401  (fixture)
from tests.test_providers import Handler, api, sse  # noqa: F401  (fixtures and helpers)


@pytest.fixture
def unwritable(tmp_path):
    """A path whose parent is a regular file: creating the directory or database raises OSError."""
    blocker = tmp_path / "blocker"
    blocker.write_text("file")
    return blocker / "ledger" / "usage.sqlite3"


def test_provider_ledger_degrades_to_memory_with_one_warning(unwritable, caplog):
    with caplog.at_level(logging.WARNING, logger="uvicorn.error"):
        ledger = ProviderLedger(unwritable)
        ledger.record("nebius", "model", "request", "0.5")
        permit = ledger.try_permit("nvidia")
        ledger.release(permit)
    assert permit and ledger.status()["nebius"]["estimated_usd"] == "0.5"
    assert len([r for r in caplog.records if "in-memory" in r.message]) == 1


@pytest.mark.asyncio
async def test_generation_completes_when_the_provider_ledger_cannot_be_written(api, unwritable, monkeypatch):
    monkeypatch.setenv("PROVIDER_LEDGER", str(unwritable))
    api(lambda request: sse({"content": "Answer [S1]."}))
    events = [e async for e in generation.stream("question", [], Handler())]
    assert "".join(e["data"] for e in events if e["type"] == "token") == "Answer [S1]."


def test_tavily_ledger_degrades_but_still_rejects_tools_outside_the_allowlist(unwritable):
    ledger = UsageLedger(unwritable)
    identity = ledger.record("tavily_search")
    ledger.finish(identity, "returned")
    assert ledger.snapshot()["estimated_credits"] == 2
    with pytest.raises(ValueError, match="allowlist"):
        ledger.record("tavily_crawl")


def test_gateway_falls_back_to_a_temporary_cache_when_its_directory_is_unwritable(unwritable, tmp_path, monkeypatch):
    monkeypatch.setattr("tempfile.gettempdir", lambda: str(tmp_path))
    gateway = LiveGateway(mode="frozen", path=unwritable.parent, ledger=UsageLedger(unwritable))
    assert gateway.path == tmp_path / "live-cache"
    snapshot = gateway.store("tavily_search", {"query": "x"}, {"content": []}, {"server": {"name": "tavily-mcp"}})
    assert gateway.inspect(snapshot["snapshot_id"])["tool"] == "tavily_search"


def test_default_profile_is_api_on_cloud_run_and_codex_locally(monkeypatch):
    monkeypatch.delenv("GENERATION_PROFILE", raising=False)
    monkeypatch.delenv("K_SERVICE", raising=False)
    assert default_profile() == "codex"
    monkeypatch.setenv("K_SERVICE", "hw2")
    assert default_profile() == "api"
    monkeypatch.setenv("GENERATION_PROFILE", "codex")
    assert default_profile() == "codex"


@pytest.mark.asyncio
@pytest.mark.parametrize("profiles, listed, message", [
    ([{"id": "codex", "label": "Codex", "available": False}, {"id": "api", "label": "Hosted", "available": True}], ["api"], ""),
    ([{"id": "codex", "label": "Codex", "available": False}, {"id": "api", "label": "Hosted", "available": False}], [], "No generation profile is available"),
])
async def test_selector_lists_only_available_profiles(page, profiles, listed, message):  # noqa: F811
    async def runtime(route):
        await route.fulfill(json={"generation_profile": "codex", "profiles": profiles})
    await page.route("**/api/runtime", runtime)
    await page.reload()
    await page.wait_for_function("typeof marked !== 'undefined'")
    await page.wait_for_function("document.getElementById('status').textContent !== 'Ready' || document.getElementById('generation-profile').dataset.ready")
    assert await page.locator("#generation-profile option").evaluate_all("o => o.map(x => x.value)") == listed
    if message:
        assert message in await page.locator("#status").inner_text()
        assert await page.locator("#generation-profile").is_disabled()
    else:
        assert await page.locator("#generation-profile").input_value() == "api"
