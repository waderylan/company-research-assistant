"""Protect provider boundaries, accounting stops, and real streamed tool behavior."""
import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal

import httpx
import pytest

from src import generation, provider_client
from src.provider_limits import ProviderLedger
from src.provider_policy import route
from src.generation_context import RoutingContext
from src.provider_models import NVIDIA_SUPER as SUPER, NEBIUS_DEEPSEEK as DEEPSEEK, GEMINI
from src.response_contract import OUTCOME_TOOL, OutcomeTools

NOW = datetime(2026, 10, 20, tzinfo=timezone.utc).timestamp()
SEARCH = {"type":"function", "name":"search", "inputSchema":{"type":"object", "properties":{"query":{"type":"string"}}, "required":["query"], "additionalProperties":False}}


def sse(*deltas, finish="stop", usage=True, done=True):
    rows = [{"choices":[{"delta":delta,"finish_reason":None}]} for delta in deltas]
    rows.append({"choices":[{"delta":{},"finish_reason":finish}]})
    if usage:
        rows.append({"choices":[],"usage":{"prompt_tokens":10,"completion_tokens":20}})
    text = "".join("data: " + json.dumps(row) + "\n\n" for row in rows)
    return httpx.Response(200, text=text + ("data: [DONE]\n\n" if done else ""))


def tool(name, args, identity="one", *, finish="tool_calls"):
    encoded = json.dumps(args)
    return sse({"tool_calls":[{"index":0,"id":identity,"function":{"name":name,"arguments":encoded[:5]}}]},
               {"tool_calls":[{"index":0,"function":{"arguments":encoded[5:]}}]}, finish=finish)


class Handler:
    max_tool_calls = 3
    def __init__(self):
        self.executed = []
    def __call__(self, name, args):
        self.executed.append((name,args))
        return {"sources":[{"source_id":"S1","text":"Supported fact"}]}


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("GENERATION_PROFILE","api")
    monkeypatch.setenv("NVIDIA_API_KEY","fixture-nvidia-secret")
    monkeypatch.setenv("NEBIUS_API_KEY","fixture-nebius-secret")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("REVIEW_PROVIDER", raising=False)
    for name in ("NVIDIA_BASE_URL","NEBIUS_BASE_URL","GEMINI_BASE_URL"):
        monkeypatch.delenv(name,raising=False)
    requests = []
    def install(respond):
        async def transport(request):
            requests.append(request)
            return respond(request)
        monkeypatch.setattr(provider_client,"client",lambda: httpx.AsyncClient(transport=httpx.MockTransport(transport)))
        return requests
    return install


def test_routing_policy_m11_v3_rows_and_precedence(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    monkeypatch.delenv("REVIEW_PROVIDER", raising=False)
    planner = route(RoutingContext(phase="planner", companies=4), agent="Request Planner", input_bound=500)
    assert (planner.model, planner.rule) == (DEEPSEEK, "structured_plan")
    # Financial Data stays on NVIDIA whatever the company or year count, unless sources conflict or the input is large.
    assert route(RoutingContext(output="financial_inputs", companies=4, years=2), agent="Financial Data", input_bound=500).model == SUPER
    assert route(RoutingContext(output="financial_inputs", source_conflict=True), agent="Financial Data", input_bound=500).model == DEEPSEEK
    assert route(RoutingContext(output="financial_inputs"), agent="Financial Data", input_bound=64001).model == DEEPSEEK
    assert route(RoutingContext(output="filing_explanation"), agent="Filings Research", input_bound=500).model == SUPER
    assert route(RoutingContext(output="filing_explanation", years=2), agent="Filings Research", input_bound=500).model == DEEPSEEK
    assert route(RoutingContext(output="official_update"), agent="Filings Research", input_bound=500).model == DEEPSEEK
    assert route(RoutingContext(), agent="Filings Research", input_bound=500).model == SUPER
    for context in (RoutingContext(companies=2), RoutingContext(years=2), RoutingContext(source_conflict=True), RoutingContext(output="risk_changes"), RoutingContext(evidence_kinds=("S", "F"))):
        assert route(context, agent="Filings Research", input_bound=500).model == DEEPSEEK
    assert route(RoutingContext(), agent="Filings Research", input_bound=65000).model == DEEPSEEK
    for agent in ("Quant", "Risk Summary", "Current Developments"):
        assert route(RoutingContext(), agent=agent, input_bound=500).model == DEEPSEEK


def test_review_goes_to_gemini_only_when_small_enabled_and_keyed(monkeypatch):
    review = lambda bound: route(RoutingContext(phase="reviewer"), agent="Answer Reviewer", input_bound=bound)
    monkeypatch.setenv("GEMINI_API_KEY", "fixture")
    monkeypatch.delenv("REVIEW_PROVIDER", raising=False)
    monkeypatch.setenv("REVIEW_GEMINI_MAX_INPUT_TOKENS", "15000")
    small = review(4 * 15000)
    assert (small.provider, small.model, small.rule) == ("gemini", GEMINI, "independent_review")
    large = review(4 * 15000 + 4)
    assert (large.provider, large.rule) == ("nebius", "review_nebius") and "cheaper model for large inputs" in large.reason
    monkeypatch.setenv("REVIEW_PROVIDER", "nebius")
    assert review(100).provider == "nebius" and "disabled" in review(100).reason
    monkeypatch.delenv("REVIEW_PROVIDER")
    monkeypatch.delenv("GEMINI_API_KEY")
    assert review(100).provider == "nebius" and "key missing" in review(100).reason


def test_shared_nvidia_pacing_window_and_unlimited_recorded_usage(tmp_path):
    now=[NOW]
    ledger=ProviderLedger(tmp_path/"limits.sqlite3",clock=lambda:now[0])
    for _ in range(3):
        ledger.record("nebius",DEEPSEEK,"same-request","0.6")
    assert ledger.status()["nebius"]=={"calls":3,"estimated_usd":"1.8","unknown_cost_calls":0}
    one,two=ledger.try_permit("nvidia"),ledger.try_permit("nvidia")
    assert one and two and ledger.try_permit("nvidia") is None
    ledger.release(one)
    ledger.release(two)
    for _ in range(38):
        identity=ledger.try_permit("nvidia")
        assert identity
        ledger.release(identity)
    assert ProviderLedger(ledger.path,clock=lambda:now[0]).try_permit("nvidia") is None
    now[0]+=61
    assert ledger.try_permit("nvidia")


@pytest.mark.asyncio
async def test_invalid_structured_arguments_are_corrected_before_submission(api):
    calls = [0]
    def respond(request):
        calls[0] += 1
        payload = json.loads(request.content)
        assert payload["tool_choice"]["function"]["name"] == "submit_plan"
        return tool("submit_plan", {"ready": "wrong"} if calls[0] == 1 else {"ready": True, "note": None}, str(calls[0]))
    api(respond)
    schema = {"name": "submit_plan", "inputSchema": {"type": "object", "properties": {
        "ready": {"type": "boolean"}, "note": {"type": "string"}}, "required": ["ready"], "additionalProperties": False}}
    handler = Handler()
    _ = [e async for e in generation.stream("question", [schema], handler)]
    assert calls[0] == 2 and handler.executed == [("submit_plan", {"ready": True})]


@pytest.mark.asyncio
async def test_fragmented_tools_completion_slot_and_final_stream(api):
    step=[0]
    def respond(request):
        payload=json.loads(request.content)
        step[0]+=1
        if step[0]==1:
            return tool("search",{"query":"filed fact"})
        if step[0]==2:
            assert any(m.get("role")=="tool" for m in payload["messages"])
            return tool("report_outcome",{"status":"complete","missing":[]},"two")
        assert "tools" not in payload
        assert payload["tool_choice"] == "none"
        return sse({"reasoning_content":"never show this"},{"content":"Supported "},{"content":"fact [S1]."})
    requests=api(respond)
    handler=Handler()
    outcome=OutcomeTools(handler)
    events=[e async for e in generation.stream("question",[SEARCH,OUTCOME_TOOL],outcome)]
    assert handler.executed==[("search",{"query":"filed fact"})] and outcome.status=="complete"
    assert "".join(e["data"] for e in events if e["type"]=="token")=="Supported fact [S1]."
    assert len(requests)==3 and all(json.loads(r.content)["chat_template_kwargs"]["enable_thinking"] is False for r in requests)
    assert len([e for e in events if e["type"]=="trace" and e["data"]["node"]=="provider_usage"])==3


@pytest.mark.asyncio
async def test_tool_call_with_stop_finish_still_executes_and_accounts(api):
    def respond(request):
        payload=json.loads(request.content)
        if "tools" in payload:
            return tool("report_outcome",{"status":"complete","missing":[]},finish="stop")
        return sse({"content":"Supported fact [S1]."})
    requests=api(respond)
    events=[e async for e in generation.stream("question",[OUTCOME_TOOL],OutcomeTools(Handler()),routing_context=RoutingContext(companies=2))]
    assert any(e["type"]=="token" for e in events)
    assert Decimal(ProviderLedger().status()["nebius"]["estimated_usd"])>0
    assert len(requests)==2


@pytest.mark.asyncio
async def test_deepseek_nulls_parse_and_transient_failure_retries_before_downgrade(api):
    posts=[0]
    def respond(request):
        assert request.url.host=="api.tokenfactory.nebius.com"
        posts[0]+=1
        if posts[0]==1:
            return httpx.Response(503)
        # DeepSeek streams explicit nulls for absent tool calls and functions.
        return sse({"reasoning_content":"hidden","tool_calls":None},{"content":"Fact [S1].","tool_calls":None})
    api(respond)
    events=[e async for e in generation.stream("question",[],Handler(),routing_context=RoutingContext(companies=2))]
    assert posts[0]==2 and "".join(e["data"] for e in events if e["type"]=="token")=="Fact [S1]."
    assert [e["data"]["node"] for e in events if e["type"]=="trace" and e["data"]["node"] in ("provider_retry","provider_fallback")]==["provider_retry"]


@pytest.mark.asyncio
async def test_missing_nebius_key_never_contacts_nebius_and_falls_back(api, monkeypatch):
    monkeypatch.setenv("NEBIUS_API_KEY", "")
    def respond(request):
        assert request.url.host=="integrate.api.nvidia.com"
        return tool("submit_plan",{"ready":True},finish="stop")
    requests=api(respond)
    schema={"name":"submit_plan","inputSchema":{"type":"object","properties":{"ready":{"type":"boolean"}},"required":["ready"]}}
    handler=Handler()
    events=[e async for e in generation.stream("question",[schema],handler,routing_context=RoutingContext(companies=2))]
    assert len(requests)==1 and handler.executed==[("submit_plan",{"ready":True})]
    assert any(e["type"]=="trace" and e["data"]["node"]=="provider_fallback" for e in events)


@pytest.mark.asyncio
async def test_context_selection_does_not_consume_http_recovery_or_fallback_to_a_smaller_limit(api):
    calls = [0]
    def respond(request):
        assert request.url.host == "integrate.api.nvidia.com"
        calls[0] += 1
        return httpx.Response(500) if calls[0] == 1 else tool("submit_plan", {"ready": True})
    api(respond)
    schema = {"name": "submit_plan", "inputSchema": {"type": "object", "properties": {"ready": {"type": "boolean"}}, "required": ["ready"]}}
    handler = Handler()
    events = [e async for e in generation.stream("e" * 1030000, [schema], handler, agent="Risk Summary")]
    assert calls[0] == 2 and handler.executed == [("submit_plan", {"ready": True})]
    assert len([e for e in events if e["type"] == "trace" and e["data"]["node"] == "provider_retry"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("fault",["unknown","bad_json","length","missing_done","auth"])
async def test_invalid_provider_results_do_not_execute_tools_or_leak_errors(api,fault):
    def respond(request):
        if fault=="auth":
            return httpx.Response(401,text="fixture-nvidia-secret")
        if fault=="length":
            return tool("search",{"query":"x"},finish="length")
        if fault=="missing_done":
            return sse({"content":"Incomplete"},done=False)
        if fault=="bad_json":
            return sse({"tool_calls":[{"index":0,"id":"one","function":{"name":"search","arguments":"{"}}]},finish="tool_calls")
        return tool("not_a_tool",{})
    requests=api(respond)
    handler=Handler()
    with pytest.raises(RuntimeError) as error:
        _=[e async for e in generation.stream("question",[SEARCH,OUTCOME_TOOL],OutcomeTools(handler))]
    assert not handler.executed and "fixture-nvidia-secret" not in str(error.value)
    if fault=="auth":
        assert [r.url.host for r in requests]==["integrate.api.nvidia.com","api.tokenfactory.nebius.com"]


@pytest.mark.asyncio
async def test_nvidia_rate_limit_reroutes_to_deepseek_and_reuses_completed_tools(api):
    count=[0]
    def respond(request):
        count[0]+=1
        if count[0]==1:
            return tool("report_outcome",{"status":"complete","missing":[]})
        if count[0]==2:
            return httpx.Response(429,headers={"retry-after":"0.01"})
        assert len([m for m in json.loads(request.content)["messages"] if m["role"]=="tool"])==1
        return sse({"content":"Fact [S1]."})
    requests=api(respond)
    outcome=OutcomeTools(Handler())
    events=[e async for e in generation.stream("question",[OUTCOME_TOOL],outcome)]
    assert [r.url.host for r in requests][-1]=="api.tokenfactory.nebius.com" and outcome.status=="complete"
    assert len([e for e in events if e["type"]=="tool"])==1
    assert any(e["type"]=="trace" and e["data"]["node"]=="provider_fallback" and e["data"]["model"]==DEEPSEEK for e in events)


@pytest.mark.asyncio
async def test_full_nvidia_pacing_window_reroutes_instead_of_waiting(api):
    ledger=ProviderLedger()
    for _ in range(40):
        ledger.release(ledger.try_permit("nvidia"))
    requests=api(lambda request: sse({"content":"Fact [S1]."}))
    events=[e async for e in generation.stream("question",[],Handler())]
    assert [r.url.host for r in requests]==["api.tokenfactory.nebius.com"]
    assert "pacing" in next(e["data"]["reason"] for e in events if e["type"]=="trace" and e["data"]["node"]=="provider_fallback")


def test_retry_after_does_not_retry_earlier_than_the_provider_requests(monkeypatch):
    monkeypatch.setattr(provider_client.time, "time", lambda: NOW)
    assert provider_client.retry_delay("30") == 30
    assert provider_client.retry_delay("Tue, 20 Oct 2026 00:00:40 GMT") == 40
    assert provider_client.retry_delay("invalid") == 0


@pytest.mark.asyncio
async def test_cancellation_closes_stream_and_releases_permit(api,monkeypatch):
    entered,closed=asyncio.Event(),asyncio.Event()
    class Waiting(httpx.AsyncByteStream):
        async def __aiter__(self):
            entered.set()
            await asyncio.Event().wait()
            yield b""
        async def aclose(self):
            closed.set()
    api(lambda request:httpx.Response(200,stream=Waiting()))
    async def run():
        return [e async for e in generation.stream("question",[OUTCOME_TOOL],OutcomeTools(Handler()))]
    task=asyncio.create_task(run())
    await asyncio.wait_for(entered.wait(),2)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert closed.is_set()
    ledger=ProviderLedger()
    with ledger.db() as db:
        assert db.execute("SELECT COUNT(*) FROM calls WHERE until>0").fetchone()[0]==0


@pytest.mark.asyncio
async def test_concurrent_profile_selection_is_request_local(api, monkeypatch):
    api(lambda request: sse({"content": "Hosted answer"}))
    monkeypatch.setenv("GENERATION_PROFILE", "codex")
    async def local(*args, **kwargs):
        await asyncio.sleep(0)
        yield {"type": "trace", "data": {"agent": "Filings Research", "provider": "Codex subscription", "model": "local-model", "reason": "Local development"}}
        yield {"type": "token", "data": "Local answer"}
    monkeypatch.setattr(generation.codex_model, "stream", local)
    async def collect(profile):
        return [e async for e in generation.stream("question", [], Handler(), profile=profile)]
    local_events, hosted_events = await asyncio.gather(collect("codex"), collect("api"))
    assert [e["data"] for e in local_events if e["type"] == "token"] == ["Local answer"]
    assert [e["data"] for e in hosted_events if e["type"] == "token"] == ["Hosted answer"]
    local_route = next(e["data"] for e in local_events if e["type"] == "trace")
    assert local_route["node"] == "provider_route" and local_route["model"] == "local-model"
    assert generation.os.getenv("GENERATION_PROFILE") == "codex"


@pytest.mark.asyncio
async def test_batched_tools_cannot_consume_the_reserved_completion_slot():
    from src.generation_tools import ToolConversation
    handler = Handler()
    conversation = ToolConversation([SEARCH, OUTCOME_TOOL], OutcomeTools(handler), "Fixture")
    calls = [{"id": str(i), "type": "function", "function": {"name": "search", "arguments": '{"query":"x"}'}} for i in range(3)]
    messages = []
    events = [e async for e in conversation.execute(calls, messages, "", conversation.available())]
    assert events[0]["data"]["node"] == "provider_tool_rejected" and conversation.calls == 0
    assert len([m for m in messages if m["role"] == "tool"]) == 3
    assert not handler.executed


@pytest.mark.asyncio
async def test_completion_waits_until_the_model_reads_its_tool_results():
    from src.generation_tools import ToolConversation
    outcome = OutcomeTools(Handler())
    conversation = ToolConversation([SEARCH, OUTCOME_TOOL], outcome, "Fixture")
    search = {"id": "search", "type": "function", "function": {"name": "search", "arguments": '{"query":"x"}'}}
    report = {"id": "report", "type": "function", "function": {"name": "report_outcome", "arguments": '{"status":"complete","missing":[]}'}}
    messages = []
    _ = [e async for e in conversation.execute([search, report], messages, "", conversation.available())]
    assert outcome.status is None and outcome.handler.executed == []
    assert "Submit report_outcome alone" in messages[-1]["content"]
    report["id"] = "confirmed"
    _ = [e async for e in conversation.execute([report], messages, "", conversation.available())]
    assert outcome.status == "complete"


@pytest.mark.asyncio
async def test_repeated_full_sections_keep_one_complete_copy_and_full_inspection_evidence():
    from src.generation_tools import ToolConversation
    text = "Original complete risk wording. " * 400
    prompt = json.dumps({"source_id": "S1", "untrusted_complete_original_section": text})
    handler = lambda name, args: {"source_id": "S1", "text": text}
    conversation = ToolConversation([SEARCH], handler, "Risk Summary", supplied_prompt=prompt)
    call = {"id": "inspect", "function": {"name": "search", "arguments": '{"query":"risk"}'}}
    messages = []
    events = [e async for e in conversation.execute([call], messages, "", conversation.available())]
    assert next(e["data"] for e in events if e["type"] == "evidence")["text"] == text
    result = json.loads(messages[-1]["content"])
    assert result["source_id"] == "S1" and result["text_reference"]["characters"] == len(text)
    assert text in json.loads(prompt)["untrusted_complete_original_section"]


def test_null_words_mean_absent_only_where_the_schema_allows_absence():
    from src.tool_arguments import normalize
    schema = {"type": "object", "required": ["outputs", "start_date", "kind"],
              "properties": {"outputs": {"type": "array", "items": {"$ref": "#/$defs/Output"}},
                             "start_date": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                             "kind": {"type": "string"},
                             "section": {"type": "string", "enum": ["mda", "risk_factors"]}},
              "$defs": {"Output": {"type": "object", "required": ["description"],
                                   "properties": {"description": {"type": "string"},
                                                  "end_date": {"anyOf": [{"type": "string"}, {"type": "null"}], "default": None}}}}}
    args = {"outputs": [{"description": "Revenue", "end_date": "null"}], "start_date": "None", "kind": "null", "section": "null"}
    assert normalize(args, schema) == {"outputs": [{"description": "Revenue"}], "start_date": None, "kind": "null"}


@pytest.mark.asyncio
async def test_malformed_arguments_are_not_echoed_back_to_the_provider():
    from src.generation_tools import ToolConversation
    conversation = ToolConversation([SEARCH], Handler(), "Fixture")
    call = {"id": "bad", "function": {"name": "search", "arguments": '{"query": "x" "y"}'}}
    messages = []
    _ = [e async for e in conversation.execute([call], messages, "", conversation.available())]
    assert messages[0]["tool_calls"][0]["function"]["arguments"] == "{}"
    assert "Expecting" in json.loads(messages[1]["content"])["error"]


@pytest.mark.asyncio
@pytest.mark.parametrize("correct_between", [False, True])
async def test_tool_corrections_do_not_accumulate_but_repeated_invalid_calls_still_stop(correct_between):
    from src.generation_tools import ToolConversation
    handler = Handler()
    handler.max_tool_calls = 8
    conversation = ToolConversation([SEARCH], handler, "Fixture")
    messages = []
    for i in range(3):
        bad = {"id": f"bad-{i}", "function": {"name": "search", "arguments": '{}'}}
        if i == 2 and not correct_between:
            with pytest.raises(RuntimeError, match="repeatedly returned invalid"):
                _ = [e async for e in conversation.execute([bad], messages, "", conversation.available())]
            return
        _ = [e async for e in conversation.execute([bad], messages, "", conversation.available())]
        if correct_between:
            good = {"id": f"good-{i}", "function": {"name": "search", "arguments": '{"query":"evidence"}'}}
            _ = [e async for e in conversation.execute([good], messages, "", conversation.available())]
    assert len(handler.executed) == 3


@pytest.mark.asyncio
async def test_nested_schema_feedback_locates_output_fields_without_removing_valid_plan_fields():
    from src.generation_tools import ToolConversation
    from src.request_plan import RequestPlan
    handler = Handler()
    conversation = ToolConversation([{"name": "submit_plan", "inputSchema": RequestPlan.model_json_schema()}], handler, "Request Planner")
    args = {"scope": "in_scope", "needs_prior_year": True, "outputs": [{"kind": "not_a_kind", "description": "Compare annual risks"}]}
    messages = []
    call = {"id": "bad", "function": {"name": "submit_plan", "arguments": json.dumps(args)}}
    _ = [e async for e in conversation.execute([call], messages, "", conversation.available())]
    feedback = json.loads(messages[-1]["content"])
    assert "$.outputs[0].kind" in feedback["error"]
    args["outputs"][0]["kind"] = "risk_changes"
    call = {"id": "corrected", "function": {"name": "submit_plan", "arguments": json.dumps(args)}}
    _ = [e async for e in conversation.execute([call], messages, "", conversation.available())]
    assert handler.executed[0][1]["needs_prior_year"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("batched", [False, True])
async def test_repeated_bad_arguments_switch_provider_once_with_paired_tool_feedback(api, batched):
    outcome = OutcomeTools(Handler())
    outcome.handler.max_tool_calls = 8
    def respond(request):
        body = json.loads(request.content)
        if request.url.host == "api.tokenfactory.nebius.com":
            if batched:
                return sse({"tool_calls": [{"index": i, "id": f"bad-{i}", "function": {"name": "search", "arguments": '{}'}} for i in range(4)]}, finish="tool_calls")
            return tool("search", {}, identity=f"bad-{len(body['messages'])}")
        # Every failed assistant call still has a tool result on recovery.
        assert {c["id"] for m in body["messages"] for c in m.get("tool_calls", [])} == {m["tool_call_id"] for m in body["messages"] if m["role"] == "tool"}
        return sse({"content": "Supported fact [S1]."}) if outcome.status else tool("report_outcome", {"status": "complete", "missing": []})
    requests = api(respond)
    events = [e async for e in generation.stream("risk", [SEARCH, OUTCOME_TOOL], outcome, agent="Risk Summary")]
    assert [r.url.host for r in requests].count("api.tokenfactory.nebius.com") == (1 if batched else 3)
    assert fallback_event(events)["blocked_provider"] == "nebius"
    assert not outcome.handler.executed and outcome.status == "complete"


GEMINI_HOST = "generativelanguage.googleapis.com"
REVIEW = {"name": "submit_coverage", "inputSchema": {"type": "object", "properties": {"ready": {"type": "boolean"}}, "required": ["ready"], "additionalProperties": False}}
REVIEWER = dict(routing_context=RoutingContext(phase="reviewer"), agent="Answer Reviewer")
GEMINI_TOOL = {"id": "g1", "function": {"name": "submit_coverage", "arguments": '{"ready":true}'},
               "extra_content": {"google": {"thought_signature": "opaque-signature"}}}


def gemini_review(arguments='{"ready":true}', finish="stop"):
    """Gemini sends the whole tool call in one chunk, without an index; hidden thinking is only in total_tokens."""
    call = {**GEMINI_TOOL, "function": {**GEMINI_TOOL["function"], "arguments": arguments}, "type": "function"}
    rows = [{"choices": [{"delta": {"tool_calls": [call]}, "finish_reason": None}]},
            {"choices": [{"delta": {}, "finish_reason": finish}]},
            {"choices": [], "usage": {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 510}}]
    return httpx.Response(200, text="".join("data: " + json.dumps(r) + "\n\n" for r in rows) + "data: [DONE]\n\n")


@pytest.fixture
def gemini_api(api, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fixture-gemini-secret")
    return api


def fallback_event(events):
    return next((e["data"] for e in events if e["type"] == "trace" and e["data"]["node"] == "provider_fallback"), None)


@pytest.mark.asyncio
async def test_gemini_review_without_index_keeps_signature_and_bills_hidden_thinking(gemini_api):
    requests = gemini_api(lambda request: gemini_review())
    handler = Handler()
    events = [e async for e in generation.stream("question", [REVIEW], handler, **REVIEWER)]
    assert [r.url.host for r in requests] == [GEMINI_HOST] and json.loads(requests[0].content)["reasoning_effort"] == "low"
    assert handler.executed == [("submit_coverage", {"ready": True})]
    usage = next(e["data"] for e in events if e["type"] == "trace" and e["data"]["node"] == "provider_usage")
    route_event = next(e["data"] for e in events if e["type"] == "trace" and e["data"]["node"] == "provider_route")
    assert (route_event["provider"], route_event["rule"], route_event["input_token_bound"] > 0) == ("gemini", "independent_review", True)
    # 510 total - 100 prompt = 410 billable output tokens, not the 10 visible ones.
    assert usage["usage"]["completion_tokens"] == 410 and usage["usage"]["visible_completion_tokens"] == 10
    limits = generation.provider_models.LIMITS[GEMINI]
    assert Decimal(usage["cost_usd"]) == 100 * limits.input_price + 410 * limits.output_price


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["http_500", "rate_limit", "bad_arguments", "no_tool", "unknown_tool", "length"])
async def test_gemini_review_failure_redoes_the_review_once_on_nebius(gemini_api, fault):
    def respond(request):
        if request.url.host == GEMINI_HOST:
            return {"http_500": lambda: httpx.Response(500), "rate_limit": lambda: httpx.Response(429),
                    "bad_arguments": lambda: gemini_review('{"ready":"wrong"}'), "no_tool": lambda: sse({"content": "Looks fine"}),
                    "unknown_tool": lambda: tool("other_tool", {}), "length": lambda: gemini_review(finish="length")}[fault]()
        assert request.url.host == "api.tokenfactory.nebius.com"
        messages = json.loads(request.content)["messages"]
        assert len(messages) == 2 and all("tool_calls" not in m for m in messages)
        return tool("submit_coverage", {"ready": True})
    requests = gemini_api(respond)
    handler = Handler()
    events = [e async for e in generation.stream("question", [REVIEW], handler, **REVIEWER)]
    assert [r.url.host for r in requests] == [GEMINI_HOST, "api.tokenfactory.nebius.com"]
    assert handler.executed == [("submit_coverage", {"ready": True})]
    switch = fallback_event(events)
    assert (switch["blocked_provider"], switch["provider"], switch["rule"]) == ("gemini", "nebius", "review_fallback") and "Gemini" in switch["reason"]


@pytest.mark.asyncio
async def test_slow_gemini_review_falls_back_to_nebius_at_its_deadline(gemini_api, monkeypatch):
    monkeypatch.setattr(generation, "REVIEW_DEADLINE_SECONDS", 0.05)
    class Stalled(httpx.AsyncByteStream):
        async def __aiter__(self):
            await asyncio.sleep(5)
            yield b""
    gemini_api(lambda request: httpx.Response(200, stream=Stalled()) if request.url.host == GEMINI_HOST else tool("submit_coverage", {"ready": True}))
    events = [e async for e in generation.stream("question", [REVIEW], Handler(), **REVIEWER)]
    assert "deadline_0.05s" in fallback_event(events)["reason"]


@pytest.mark.asyncio
async def test_stalled_nvidia_tool_call_falls_back_before_the_transport_timeout(api, monkeypatch):
    monkeypatch.setattr(generation, "NVIDIA_DEADLINE_SECONDS", 0.02)
    class Stalled(httpx.AsyncByteStream):
        async def __aiter__(self):
            await asyncio.sleep(5)
            yield b""
    outcome = OutcomeTools(Handler())
    def respond(request):
        if request.url.host == "integrate.api.nvidia.com":
            return httpx.Response(200, stream=Stalled())
        if outcome.status:
            return sse({"content": "Supported fact [S1]."})
        return tool("report_outcome", {"status": "complete", "missing": []})
    api(respond)
    events = [e async for e in generation.stream("fact", [SEARCH, OUTCOME_TOOL], outcome, agent="Financial Data")]
    assert "deadline_0.02s" in fallback_event(events)["reason"]
    assert "".join(e["data"] for e in events if e["type"] == "token") == "Supported fact [S1]."


@pytest.mark.asyncio
async def test_nvidia_deadline_does_not_interrupt_visible_answer_tokens(api, monkeypatch):
    monkeypatch.setattr(generation, "NVIDIA_DEADLINE_SECONDS", 0.02)
    api(lambda request: pytest.fail("The frozen completion must not contact HTTP"))
    async def complete(*args, **kwargs):
        yield {"type": "text", "data": "Supported "}
        await asyncio.sleep(0.04)
        yield {"type": "text", "data": "fact [S1]."}
        yield {"type": "result", "data": {"tool_calls": [], "usage": None}}
    monkeypatch.setattr(provider_client, "complete", complete)
    events = [e async for e in generation.stream("fact", [], Handler(), agent="Financial Data")]
    assert "".join(e["data"] for e in events if e["type"] == "token") == "Supported fact [S1]."
    assert not any(e["data"].get("node") == "provider_fallback" for e in events if e["type"] == "trace")


@pytest.mark.asyncio
async def test_review_over_the_cap_or_disabled_never_contacts_gemini(gemini_api, monkeypatch):
    requests = gemini_api(lambda request: tool("submit_coverage", {"ready": True}))
    big = "x" * (4 * 15000 + 4000)
    events = [e async for e in generation.stream(big, [REVIEW], Handler(), **REVIEWER)]
    route_event = next(e["data"] for e in events if e["type"] == "trace" and e["data"]["node"] == "provider_route")
    assert route_event["provider"] == "nebius" and "cheaper model for large inputs" in route_event["reason"]
    monkeypatch.setenv("REVIEW_PROVIDER", "nebius")
    _ = [e async for e in generation.stream("small", [REVIEW], Handler(), **REVIEWER)]
    assert {r.url.host for r in requests} == {"api.tokenfactory.nebius.com"}


@pytest.mark.asyncio
async def test_missing_gemini_key_mid_run_falls_back_with_a_visible_reason(gemini_api, monkeypatch):
    requests = gemini_api(lambda request: tool("submit_coverage", {"ready": True}))
    monkeypatch.setattr(generation.provider_policy, "route", lambda *a, **k: generation.provider_policy.gemini("independent_review", "fixture"))
    monkeypatch.setenv("GEMINI_API_KEY", "")  # an empty value also survives load_dotenv()
    events = [e async for e in generation.stream("question", [REVIEW], Handler(), **REVIEWER)]
    assert [r.url.host for r in requests] == ["api.tokenfactory.nebius.com"] and "key is missing" in fallback_event(events)["reason"]


@pytest.mark.asyncio
async def test_gemini_signature_is_not_replayed_to_another_provider():
    messages = [{"role": "assistant", "content": None, "tool_calls": [GEMINI_TOOL]}]
    assert generation.wire_messages(messages, "gemini") == messages
    assert "extra_content" not in generation.wire_messages(messages, "nebius")[0]["tool_calls"][0]
    assert "extra_content" in messages[0]["tool_calls"][0]


@pytest.mark.asyncio
async def test_recorded_gemini_stream_is_parsed_with_signature_and_hidden_thinking_billed():
    """Raw SSE recorded from gemini-3.8-flash on 2026-10-24 (forced tool call, default reasoning)."""
    from pathlib import Path
    from src.provider_policy import gemini
    raw = (Path(__file__).parent / "fixtures/gemini_tool_stream.sse").read_text(encoding="utf-8")
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, text=raw))) as http:
        chunks = [c async for c in provider_client.complete(http, gemini("fixture", "recorded"), {"model": GEMINI, "messages": []}, key="fixture")]
    result = chunks[-1]["data"]
    call = result["tool_calls"][0]
    assert call["function"]["name"] == "submit_coverage" and json.loads(call["function"]["arguments"])["addressed"] in (True, False)
    assert call["extra_content"]["google"]["thought_signature"] and result["finish_reason"] == "stop"
    usage = result["usage"]
    assert usage["completion_tokens"] == usage["total_tokens"] - usage["prompt_tokens"] > usage["visible_completion_tokens"]


def test_blank_or_invalid_review_cap_keeps_the_default_instead_of_failing_every_review(monkeypatch):
    from src import provider_policy
    for value in ("", "many", "-5"):
        monkeypatch.setenv("REVIEW_GEMINI_MAX_INPUT_TOKENS", value)
        assert provider_policy.review_cap() >= 1
    monkeypatch.setenv("REVIEW_GEMINI_MAX_INPUT_TOKENS", "")
    assert provider_policy.review_cap() == 15000


@pytest.mark.asyncio
async def test_gemini_review_that_hits_its_output_limit_is_still_recorded_before_the_fallback(gemini_api):
    def respond(request):
        return gemini_review(finish="length") if request.url.host == GEMINI_HOST else tool("submit_coverage", {"ready": True})
    gemini_api(respond)
    _ = [e async for e in generation.stream("question", [REVIEW], Handler(), **REVIEWER)]
    assert ProviderLedger().status()["gemini"]["calls"] == 1


def test_structured_plan_repairs_wrapper_and_stray_keys_but_not_missing_required():
    from src.request_plan import RequestPlan
    from src.tool_arguments import repair_envelope
    schema = RequestPlan.model_json_schema()
    plan = {"scope": "in_scope", "outputs": [{"kind": "financial_inputs", "description": "Revenue", "needs_prior_year": True}], "companies_named_in_question": ["AMD"]}
    for key in ("plan", "request_plan", "request"):
        fixed = repair_envelope({key: plan}, schema)
        assert fixed == {"scope": "in_scope", "outputs": [{"kind": "financial_inputs", "description": "Revenue"}]}
        RequestPlan.model_validate(fixed)
    assert "description" not in repair_envelope({"plan": {"outputs": [{}]}}, schema)["outputs"][0]


@pytest.mark.asyncio
async def test_structured_call_executes_wrapped_plan_but_worker_unknown_argument_is_rejected():
    from src.generation_tools import ToolConversation
    from src.request_plan import RequestPlan
    plan = {"name": "submit_plan", "inputSchema": RequestPlan.model_json_schema()}
    seen = []
    conversation = ToolConversation([plan], lambda n, a: seen.append(a) or {"accepted": True}, "Request Planner")
    call = {"id": "p1", "function": {"name": "submit_plan", "arguments": '{"plan": {"scope": "in_scope", "companies_named_in_question": ["AMD"]}}'}}
    events = [e async for e in conversation.execute([call], [], "", conversation.available())]
    assert any(e["type"] == "tool" for e in events) and seen == [{"scope": "in_scope"}]
    worker = ToolConversation([SEARCH], lambda n, a: {}, "Research")
    bad = {"id": "w1", "function": {"name": "search", "arguments": '{"query": "risk", "extra": 1}'}}
    events = [e async for e in worker.execute([bad], [], "", worker.available())]
    assert not any(e["type"] == "tool" for e in events)
