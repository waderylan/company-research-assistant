"""Planner-owned scope replies, web-only updates for unindexed issuers, and the Tavily default."""

import pytest
from pydantic import ValidationError

from src.current_developments import WEB_LABEL, web_only_turn
from src.request_plan import RequestPlan
from src.research_workflow import events
from tests.test_current_developments import Responses
from tests.test_supervisor import Index

WEB_PLAN = {"scope": "web_only", "external_companies": ["Apple"], "timeframe": "recent",
            "outputs": [{"kind": "current_developments", "description": "Recent Apple announcements"}]}


@pytest.mark.parametrize("plan", [
    {"scope": "greeting"},
    {"scope": "web_only", "outputs": [{"kind": "current_developments", "description": "News"}]},
    {"scope": "in_scope"},
])
def test_plan_requires_a_short_reply_or_researchable_outputs(plan):
    with pytest.raises(ValidationError):
        RequestPlan.model_validate(plan)


def test_long_reply_is_shortened_and_outside_names_are_cleaned():
    plan = RequestPlan.model_validate({"scope": "off_domain", "reply": "word " * 120})
    assert len(plan.reply.split()) == 90
    plan = RequestPlan.model_validate({**WEB_PLAN, "external_companies": ["Tesla, Inc.", " "]})
    assert plan.external_companies == ["Tesla Inc."]


@pytest.mark.asyncio
@pytest.mark.parametrize("companies, years", [([], []), (["QCOM"], [2025])])
async def test_planner_reply_ends_the_turn_without_workers_or_a_gap_message(monkeypatch, companies, years):
    monkeypatch.setenv("REQUEST_PLANNER", "semantic")
    async def model(prompt, tools, handler, **kwargs):
        assert kwargs["agent"] == "Request Planner" and "fact_sheet" in prompt
        handler("submit_plan", {"scope": "off_domain", "reply": "I cover NVIDIA, AMD, Intel and Qualcomm filings; I cannot write poems."})
        yield {"type": "token", "data": ""}

    async def worker(state, writer):
        raise AssertionError("no worker runs for a planner reply")
    result = [e async for e in events(Index(), "Write me a poem about my cat.", companies, years, model_stream=model,
                                      worker_overrides={w: worker for w in ("research", "current", "web", "data", "risk", "quant")})]
    answer = next(e["data"] for e in result if e["type"] == "answer")
    assert "cannot write poems" in answer and "Select at least one" not in answer
    assert result[-1]["data"]["status"] == "completed"
    assert any(e["type"] == "trace" and e["data"].get("node") == "request_scope" and e["data"]["decision"] == "off_domain" for e in result)


@pytest.mark.asyncio
async def test_web_only_update_is_labeled_by_code_and_never_official():
    row = {"url": "https://www.apple.com/newsroom/2026/10/fixture", "title": "Apple announces a product", "content": "Apple announced a new product on October 20, 2026.", "published_date": "2026-10-20"}
    gateway = Responses({"results": [row]})
    state = {"question": "What has Apple announced recently?", "companies": ["NVDA"], "years": [2025], "request_plan": {**WEB_PLAN, "outputs": [{"id": "R1", **WEB_PLAN["outputs"][0]}]}}

    async def model(prompt, tools, handler, **kwargs):
        # Only the web-only search tool is offered; companies outside the plan are rejected.
        assert "output_id" not in str(tools[0])
        with pytest.raises(ValueError):
            handler("search_web", {"companies": ["Tesla"], "query": "news"})
        handler("search_web", {"companies": ["Apple"], "query": "product announcements", "topic": "news"})
        handler("report_outcome", {"status": "complete", "missing": []})
        yield {"type": "token", "data": "Apple announced a new product on October 20, 2026 [W1]."}
    emitted = []
    result = await web_only_turn(state, emitted.append, gateway=gateway, model_stream=model)
    assert result["answer"].startswith(WEB_LABEL) and "[W1]" in result["answer"]
    assert result["live_sources"]["W1"]["source_tier"] == "third_party"
    assert gateway.calls[0][1]["query"].startswith("Apple") and not result["partial"]
    assert emitted[0] == {"type": "token", "data": WEB_LABEL + "\n\n"}


@pytest.mark.asyncio
async def test_outside_company_case_and_citation_error_recover_using_registered_evidence_only():
    gateway = Responses({"results": [{"url": "https://example.org/apple-update", "title": "Apple product announcement",
        "content": "Apple announced a new product on October 20, 2026.", "published_date": "2026-10-20"}]})
    state = {"question": "recent developments at apple", "companies": ["AMD"], "years": [2024, 2025],
             "request_plan": {**WEB_PLAN, "external_companies": ["apple"]}}
    calls = []
    async def model(prompt, tools, handler, **kwargs):
        calls.append(bool(tools))
        if tools:
            handler("search_web", {"companies": ["Apple"], "query": "product news", "topic": "news"})
            result = handler("report_outcome", {"status": "complete", "missing": []})
            assert result["available_citations"] == ["[W1]"]
            yield {"type": "token", "data": "Apple announced a product [W99]."}
        else:
            assert "registered_evidence" in prompt and "October 20, 2026" in prompt
            yield {"type": "token", "data": "October 20, 2026: Apple announced a new product [W1]."}
    result = await web_only_turn(state, lambda e: None, gateway=gateway, model_stream=model)
    assert calls == [True, False] and len(gateway.calls) == 1
    assert not result["partial"] and "[W99]" not in result["answer"]
    assert result["live_sources"]["W1"]["company"] == "apple"


def test_dated_web_citations_normalize_only_when_id_and_publication_date_match():
    from src.response_contract import checked_answer
    registered = {"W2": {"published_date": "2026-10-08T12:00:00Z"}}
    answer, cited = checked_answer("Update [W2, published 2026-10-08].", registered, lambda e: None)
    assert answer == "Update [W2] (published 2026-10-08)." and cited == {"W2"}
    for citation in ("[W99, published 2026-10-08]", "[W2, published 2026-10-09]"):
        answer, cited = checked_answer("Update " + citation, registered, lambda e: None)
        assert "[unverified source]" in answer and not cited


@pytest.mark.asyncio
async def test_web_only_search_failure_is_reported_as_unavailable_not_as_no_news():
    state = {"question": "What has Apple announced recently?", "companies": ["NVDA"], "years": [2025], "request_plan": {**WEB_PLAN, "outputs": [{"id": "R1", **WEB_PLAN["outputs"][0]}]}}

    async def model(prompt, tools, handler, **kwargs):
        handler("search_web", {"companies": ["Apple"], "query": "news"})
        handler("report_outcome", {"status": "complete", "missing": []})
        yield {"type": "token", "data": ""}
    result = await web_only_turn(state, lambda e: None, gateway=Responses({"error": "rate limit"}), model_stream=model)
    assert result["partial"] and result["answer"].startswith(WEB_LABEL)
    assert any("Live search unavailable" in gap for gap in result["missing_outputs"])


@pytest.mark.asyncio
async def test_mixed_request_runs_the_indexed_worker_and_a_labeled_web_section(monkeypatch):
    monkeypatch.setenv("REQUEST_PLANNER", "semantic")
    async def model(prompt, tools, handler, **kwargs):
        if kwargs["agent"] == "Request Planner":
            handler("submit_plan", {"scope": "web_only", "external_companies": ["Apple"], "timeframe": "recent", "outputs": [
                {"kind": "filing_explanation", "description": "Qualcomm revenue drivers"},
                {"kind": "current_developments", "description": "Recent Apple news", "external": True}]})
        else:
            handler("submit_coverage", {"results": [{"id": "R1", "addressed": True, "citations": ["S1"], "missing": ""}, {"id": "R2", "addressed": True, "citations": ["W1"], "missing": ""}], "missing_requests": [], "unsupported_claims": []})
        yield {"type": "token", "data": ""}

    async def research(state, writer):
        return {"answer": "Qualcomm revenue grew [S1].", "research_sources": {"S1": {"source_id": "S1", "kind": "filing_passage", "company": "QCOM", "fiscal_year": 2025, "text": "Revenue grew.", "chunk_id": "c1", "inspection_url": "/api/sources/c1"}}}

    async def web(state, writer):
        assert state["request_plan"]["external_companies"] == ["Apple"]
        return {"answer": WEB_LABEL + "\n\nApple news [W1].", "live_sources": {"W1": {"source_id": "W1", "kind": "live_source", "company": "Apple", "text": "Apple news", "url": "https://example.com/a", "snapshot_id": "s", "text_sha256": "h"}}}

    async def current(state, writer):
        raise AssertionError("an outside company never uses the filing-anchored worker")
    result = [e async for e in events(Index(), "Explain Qualcomm revenue and summarize Apple news", ["QCOM"], [2025], model_stream=model,
                                      worker_overrides={"research": research, "web": web, "current": current})]
    answer = next(e["data"] for e in reversed(result) if e["type"] == "answer")
    assert "From the filings" in answer and "Web-only update (not filing-grounded)" in answer and WEB_LABEL in answer


def test_risk_live_check_defaults_off(monkeypatch):
    from src.risk_live import RiskLiveChecks
    monkeypatch.delenv("RISK_LIVE_CHECK", raising=False)
    assert RiskLiveChecks({"question": "Compare risks", "companies": ["AMD"]}, None, gateway=object()).enabled is False
    monkeypatch.setenv("RISK_LIVE_CHECK", "on")
    assert RiskLiveChecks({"question": "Compare risks", "companies": ["AMD"]}, None, gateway=object()).enabled is True


@pytest.mark.asyncio
@pytest.mark.parametrize("needs_prior_year, expected", [(True, [2024, 2025]), (False, [2025])])
async def test_inferred_years_widen_only_when_the_plan_compares_years(monkeypatch, needs_prior_year, expected):
    monkeypatch.setenv("REQUEST_PLANNER", "semantic")
    seen = {}

    async def model(prompt, tools, handler, **kwargs):
        if kwargs["agent"] == "Request Planner":
            handler("submit_plan", {"scope": "in_scope", "needs_prior_year": needs_prior_year, "outputs": [{"kind": "filing_explanation", "description": "Qualcomm revenue drivers"}]})
        else:
            handler("submit_coverage", {"results": [{"id": "R1", "addressed": True, "citations": ["S1"], "missing": ""}], "missing_requests": [], "unsupported_claims": []})
        yield {"type": "token", "data": ""}

    async def research(state, writer):
        seen["years"] = state["years"]
        return {"answer": "Qualcomm revenue grew [S1].", "research_sources": {"S1": {"source_id": "S1", "kind": "filing_passage", "company": "QCOM", "fiscal_year": 2025, "text": "Revenue grew.", "chunk_id": "c1", "inspection_url": "/api/sources/c1"}}}
    [e async for e in events(Index(), "What changed for Qualcomm?", ["QCOM"], [2025], model_stream=model, years_inferred=True,
                             worker_overrides={"research": research})]
    assert seen["years"] == expected


def test_coverage_gap_names_covered_years_and_the_nearest_year():
    from src.research_workflow import scope_error
    message = scope_error("Compare gross margin from FY2024 to FY2026", ["AMD", "INTC"], [2024], {"AMD": [2024, 2025], "INTC": [2024, 2025]})
    assert "AMD: 2024, 2025" in message and "FY2025 (nearest to FY2026)" in message


@pytest.mark.asyncio
async def test_unusable_planner_result_is_traced_before_rules_fallback(monkeypatch):
    monkeypatch.setenv("REQUEST_PLANNER", "semantic")
    async def model(prompt, tools, handler, **kwargs):
        handler("submit_plan", {"scope": "in_scope", "start_date": "2026-05-01", "end_date": "2026-01-01",
                                "outputs": [{"kind": "filing_explanation", "description": "Qualcomm revenue drivers"}]})
        yield {"type": "token", "data": ""}

    async def research(state, writer):
        return {"answer": "Qualcomm revenue grew [S1].", "research_sources": {"S1": {"source_id": "S1", "kind": "filing_passage", "company": "QCOM", "fiscal_year": 2025, "text": "Revenue grew.", "chunk_id": "c1", "inspection_url": "/api/sources/c1"}}}
    result = [e async for e in events(Index(), "Explain Qualcomm revenue drivers", ["QCOM"], [2025], model_stream=model,
                                      worker_overrides={"research": research})]
    fallback = [e["data"] for e in result if e["type"] == "trace" and e["data"].get("node") == "planner_fallback"]
    assert len(fallback) == 1 and "Research dates are reversed" in fallback[0]["error"]
