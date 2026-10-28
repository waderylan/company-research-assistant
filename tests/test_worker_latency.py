"""Protect retrieval isolation and genuine streaming with fewer worker rounds."""

import asyncio
import json

import httpx
import pytest

from src import generation, provider_client
from src.response_contract import OUTCOME_TOOL, OutcomeTools
from src.retrieval_cache import RetrievalCache
from src.research_workflow import ResearchTools
from tests.test_providers import Handler, api, sse, tool
from tests.test_research import small_index


def test_retrieval_reuses_vectors_and_scoped_rows_without_sharing_mutable_results(small_index, monkeypatch):
    counts = {"embedding": 0, "query": 0}
    original_embedding = small_index.embedding
    def embed(texts):
        counts["embedding"] += 1
        return original_embedding(texts)
    monkeypatch.setattr(small_index, "embedding", embed)
    original_collection = small_index.client.get_collection
    class Collection:
        def __init__(self, collection):
            self.collection = collection
            self.name = collection.name
        def query(self, **kwargs):
            counts["query"] += 1
            return self.collection.query(**kwargs)
    monkeypatch.setattr(small_index.client, "get_collection", lambda *a, **kw: Collection(original_collection(*a, **kw)))
    first = small_index.search("revenue", ["AMD"], [2025])
    first[0]["text"] = "Caller mutation"
    repeated = small_index.search("revenue", ["AMD"], [2025])
    assert all(row["text"] != "Caller mutation" for row in repeated)
    assert counts == {"embedding": 1, "query": 1}
    other = small_index.search("revenue", ["NVDA"], [2025])
    assert {row["company"] for row in other} == {"NVDA"}
    small_index.search("revenue", ["AMD"], [2024])
    assert counts == {"embedding": 1, "query": 3}
    active = small_index.path / "active.json"
    active.write_text(json.dumps({"fingerprint": "different-corpus", "collection": "fixture"}))
    with pytest.raises(ValueError, match="Corpus/settings changed"):
        small_index.search("revenue", ["AMD"], [2025])
    small_index.fingerprint = "different-corpus"
    small_index.search("revenue", ["AMD"], [2025])
    assert counts == {"embedding": 2, "query": 4}


def test_retrieval_cache_evicts_the_least_recently_used_entry():
    cache = RetrievalCache(2)
    cache.get("a", lambda: 1)
    cache.get("b", lambda: 2)
    assert cache.get("a", lambda: 99) == 1
    cache.get("c", lambda: 3)
    assert cache.get("b", lambda: 4) == 4


def test_inspection_batch_preserves_ids_and_does_not_partially_update_on_failure(small_index, monkeypatch):
    tools = ResearchTools(small_index, ["AMD"], [2025])
    registered = tools.register(small_index.search("revenue", ["AMD"], [2025]))
    ids = [row["source_id"] for row in registered]
    original = small_index.inspect
    def fail_second(chunk):
        if chunk == registered[1]["chunk_id"]:
            raise ValueError("Corrupt second passage")
        return original(chunk)
    monkeypatch.setattr(small_index, "inspect", fail_second)
    with pytest.raises(ValueError, match="Corrupt second"):
        tools("inspect_sources", {"source_ids": ids})
    assert not any("context" in source for source in tools.sources.values())
    monkeypatch.setattr(small_index, "inspect", original)
    inspected = tools("inspect_sources", {"source_ids": ids})["sources"]
    assert [row["source_id"] for row in inspected] == ids
    assert all(row["context"] == tools.sources[row["source_id"]]["context"] for row in inspected)
    with pytest.raises(ValueError, match="distinct registered"):
        tools("inspect_sources", {"source_ids": [ids[0], ids[0]]})
    with pytest.raises(KeyError):
        tools("inspect_sources", {"source_ids": [ids[0], "S999"]})


@pytest.mark.asyncio
async def test_batch_inspection_preserves_handed_off_evidence_identity(small_index):
    from src.research_workflow import research_turn
    handed = {"source_id": "S99", "kind": "filing_passage", "text": "Verified prior risk wording"}
    async def model(prompt, schema, handler, **kwargs):
        found = handler("inspect_sources", {"source_ids": ["S1", "S99"]})["sources"]
        assert found[0]["source_id"] == "S1" and found[0]["context"]
        assert found[1] == handed
        handler("report_outcome", {"status": "complete", "missing": []})
        yield {"type": "token", "data": "Prior risk wording [S99]."}
    result = await research_turn(small_index, {"question": "Explain AMD filing context", "companies": ["AMD"],
        "years": [2025], "analysis_sources": {"S99": handed}}, lambda event: None, model_stream=model)
    assert result["research_sources"]["S99"] == handed


@pytest.mark.asyncio
async def test_repeated_research_reuses_original_query_but_mixed_tasks_keep_their_scope(small_index, monkeypatch):
    from src.research_workflow import research_turn
    embeddings = []
    original = small_index.embedding
    def embed(texts):
        embeddings.extend(texts)
        return original(texts)
    monkeypatch.setattr(small_index, "embedding", embed)
    async def model(prompt, schema, handler, **kwargs):
        handler("report_outcome", {"status": "complete", "missing": []})
        yield {"type": "token", "data": "The filing discusses revenue [S1]."}
    state = {"question": "Explain AMD revenue and use filings only.", "companies": ["AMD"], "years": [2025]}
    for description in ("Explain filed revenue", "Discuss annual revenue"):
        plan = {"outputs": [{"kind": "filing_explanation", "description": description}]}
        await research_turn(small_index, {**state, "request_plan": plan}, lambda event: None, model_stream=model)
    assert embeddings == [state["question"]]
    plan["outputs"].append({"kind": "current_developments", "description": "Find recent news"})
    await research_turn(small_index, {**state, "request_plan": plan}, lambda event: None, model_stream=model)
    assert embeddings == [state["question"], "Discuss annual revenue"]


@pytest.mark.asyncio
@pytest.mark.parametrize("fragment_size", [1, 7, 64])
async def test_combined_answer_streams_real_argument_deltas_before_transport_completion(api, monkeypatch, fragment_size):
    answer = 'Reported "revenue" [S1].\nSecond line — 😀'
    encoded = json.dumps({"status": "complete", "missing": [], "answer": answer})
    finished = asyncio.Event()
    requests = []
    class Body(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b'data: {"choices":[{"delta":{"reasoning_content":"never display"}}]}\n\n'
            for pos in range(0, len(encoded), fragment_size):
                call = {"index": 0, "function": {"arguments": encoded[pos:pos + fragment_size]}}
                if not pos:
                    call.update(id="completion", type="function")
                    call["function"]["name"] = "report_outcome"
                yield ("data: " + json.dumps({"choices": [{"delta": {"tool_calls": [call]}}]}) + "\n\n").encode()
                await asyncio.sleep(0)
            finished.set()
            yield b'data: {"choices":[{"delta":{},"finish_reason":"tool_calls"}]}\n\ndata: {"choices":[],"usage":{"prompt_tokens":10,"completion_tokens":20}}\n\ndata: [DONE]\n\n'
    async def transport(request):
        requests.append(request)
        assert "answer" in json.loads(request.content)["tools"][0]["function"]["parameters"]["properties"]
        return httpx.Response(200, stream=Body())
    api(lambda r: None)  # Configure fixture keys; use the real streaming transport below.
    monkeypatch.setattr(provider_client, "client", lambda: httpx.AsyncClient(transport=httpx.MockTransport(transport)))
    outcome = OutcomeTools(Handler())
    tokens = []
    async for event in generation.stream("Answer the supplied fact", [OUTCOME_TOOL], outcome, agent="Risk Summary"):
        if event["type"] == "token":
            if not tokens:
                assert not finished.is_set() and outcome.status is None
            tokens.append(event["data"])
    assert "".join(tokens) == answer
    assert outcome.status == "complete" and outcome.missing == []
    assert len(requests) == 1


@pytest.mark.asyncio
async def test_invalid_completion_metadata_is_corrected_without_streaming_its_answer(api):
    calls = []
    def respond(request):
        calls.append(request)
        if len(calls) == 1:
            return tool("report_outcome", {"status": "complete", "missing": ["missing fact"], "answer": "Do not stream this"})
        return tool("report_outcome", {"status": "partial", "missing": ["missing fact"], "answer": "Evidence is insufficient."}, identity="fixed")
    api(respond)
    outcome = OutcomeTools(Handler())
    events = [e async for e in generation.stream("question", [OUTCOME_TOOL], outcome, agent="Risk Summary")]
    assert "".join(e["data"] for e in events if e["type"] == "token") == "Evidence is insufficient."
    assert outcome.status == "partial" and outcome.missing == ["missing fact"]


@pytest.mark.asyncio
@pytest.mark.parametrize("agent,name", [("Request Planner", "submit_plan"), ("Answer Reviewer", "submit_coverage")])
async def test_structured_stages_do_not_receive_worker_completion_instructions(api, agent, name):
    schema = {"name": name, "inputSchema": {"type": "object", "properties": {"ready": {"type": "boolean"}}, "required": ["ready"], "additionalProperties": False}}
    def respond(request):
        body = json.loads(request.content)
        assert "report_outcome" not in body["messages"][0]["content"]
        assert "answer" not in body["tools"][0]["function"]["parameters"]["properties"]
        return tool(name, {"ready": True})
    requests = api(respond)
    _ = [e async for e in generation.stream("Submit the structured result", [schema], Handler(), agent=agent)]
    assert len(requests) == 1


@pytest.mark.asyncio
async def test_late_invalid_completion_field_cannot_mark_streamed_text_complete(api):
    # An otherwise valid prefix can stream before a later schema error arrives.
    # The result must fail rather than approve that draft or append a retry answer.
    encoded = json.dumps({"status": "complete", "missing": [], "answer": "Draft fact [S1].", "undeclared": True})
    split = encoded.index(', "undeclared"')
    api(lambda request: sse({"tool_calls": [{"index": 0, "id": "completion", "function": {
        "name": "report_outcome", "arguments": encoded[:split]}}]},
        {"tool_calls": [{"index": 0, "function": {"arguments": encoded[split:]}}]}, finish="tool_calls"))
    outcome = OutcomeTools(Handler())
    with pytest.raises(RuntimeError, match="rejected"):
        _ = [e async for e in generation.stream("question", [OUTCOME_TOOL], outcome, agent="Risk Summary")]
    assert outcome.status is None


@pytest.mark.asyncio
async def test_bundled_nvidia_fallback_completion_is_not_presented_as_a_token_stream(api):
    calls = []
    def respond(request):
        payload = json.loads(request.content)
        calls.append(request.url.host)
        if len(calls) == 1:
            # Non-retryable Nebius failure before any visible prose.
            return httpx.Response(400)
        if "tools" in payload:
            return tool("report_outcome", {"status": "complete", "missing": [], "answer": "Bundled draft [S1]."})
        return sse({"content": "Streamed "}, {"content": "answer [S1]."})
    api(respond)
    events = [e async for e in generation.stream("question", [OUTCOME_TOOL], OutcomeTools(Handler()), agent="Risk Summary")]
    assert calls == ["api.tokenfactory.nebius.com", "integrate.api.nvidia.com", "integrate.api.nvidia.com"]
    assert [e["data"] for e in events if e["type"] == "token"] == ["Streamed ", "answer [S1]."]


@pytest.mark.asyncio
@pytest.mark.parametrize("corrected", [True, False])
async def test_missing_worker_report_gets_one_forced_tool_retry_without_approving_prose(api, corrected):
    outcome = OutcomeTools(Handler())
    def respond(request):
        body = json.loads(request.content)
        if len(body["messages"]) == 2:
            return sse({"content": "Unverified draft, not a completion."})
        assert outcome.status is None
        assert [t["function"]["name"] for t in body["tools"]] == ["report_outcome"]
        assert body["tool_choice"] == {"type": "function", "function": {"name": "report_outcome"}}
        return (tool("report_outcome", {"status": "complete", "missing": [], "answer": "Supported fact [S1]."})
                if corrected else sse({"content": "Still omitted the report."}))
    requests = api(respond)
    events = []
    async def run():
        async for event in generation.stream("question", [{"name": "lookup", "inputSchema": {"type": "object"}}, OUTCOME_TOOL], outcome, agent="Risk Summary"):
            events.append(event)
    if corrected:
        await run()
        assert outcome.status == "complete"
        assert "".join(e["data"] for e in events if e["type"] == "token") == "Supported fact [S1]."
    else:
        with pytest.raises(RuntimeError, match="omitted"):
            await run()
        assert outcome.status is None and not any(e["type"] == "token" for e in events)
    assert len(requests) == 2
    assert sum(e["type"] == "trace" and e["data"].get("node") == "provider_completion_retry" for e in events) == 1
