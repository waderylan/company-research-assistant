"""Regression contracts for requested outputs, scoped acquisition and corrections."""
import json

import pytest

from src.current_developments import LiveTools, current_turn
from src.financial_workflow import request_filters
from src.quant_workflow import prefetch_for_analysis
from src.request_plan import coverage, prior_year_scope, RequestPlan
from src.research_workflow import events, research_turn
from src.web_evidence import clean_text
from tests.test_current_developments import Responses
from tests.test_supervisor import source
from tests.test_research import small_index


@pytest.mark.parametrize("quarter", ["Q4", "fourth quarter", "fourth-quarter"])
def test_q4_period_and_compatible_prefetch(quarter):
    question = f"Show AMD FY2025 {quarter} revenue and gross profit"
    assert request_filters(question)["period"] == "Q4"
    assert [(r["period"], r["basis"]) for r in prefetch_for_analysis(question)] == [("FY", "annual"), ("Q3", "ytd")]


@pytest.mark.asyncio
@pytest.mark.parametrize("quarter", [None, "fourth-quarter"])
async def test_semantic_outputs_keep_data_and_required_derivation(monkeypatch, quarter):
    monkeypatch.setenv("REQUEST_PLANNER", "semantic")
    class Index:
        def coverage(self):
            return {"AMD": [2024, 2025]}
    outputs = [{"kind": "financial_inputs", "description": "AMD FY2025 revenue"}]
    if not quarter:
        outputs.append({"kind": "filing_explanation", "description": "Explain AMD FY2025 strategy and current liabilities"})
    async def model(prompt, tools, handler, **kwargs):
        if kwargs["agent"] == "Request Planner":
            handler("submit_plan", {"outputs": outputs})
        else:
            handler("submit_coverage", {"results": [{"id": f"R{i}", "addressed": True, "citations": ["F1"], "missing": ""} for i in range(1, len(outputs) + 1)], "missing_requests": [], "unsupported_claims": []})
        yield {"type": "token", "data": ""}
    called = []
    async def worker(state, emit):
        called.append(state["worker_output"])
        return {"answer": "Independent revenue [F1]." if len(called) == 1 else "Independent specialist result [F1].", "financial_sources": {"F1": source(company="AMD")}}
    question = f"Show AMD FY2025 {quarter} revenue" if quarter else "Show AMD FY2025 revenue and current liabilities and explain its business strategy. Use filings only."
    result = [e async for e in events(Index(), question, ["AMD"], [2025], model_stream=model, worker_overrides={w: worker for w in ("data", "quant", "research")})]
    assert called == (["financial_inputs", "checked_calculations"] if quarter else ["financial_inputs", "filing_explanation"])
    answer = next(e["data"] for e in reversed(result) if e["type"] == "answer")
    assert ("Independent specialist result" if quarter else "Independent revenue") in answer


def test_prior_year_uses_target_even_when_latest_year_differs():
    assert prior_year_scope(["NVDA"], {"NVDA": [2024, 2025, 2026]}, 2025) == [2024, 2025]
    assert prior_year_scope(["NVDA"], {"NVDA": [2024, 2025, 2026]}) == [2025, 2026]


@pytest.mark.asyncio
async def test_uncovered_history_does_not_substitute_or_disable_outside_news(monkeypatch):
    monkeypatch.setenv("REQUEST_PLANNER", "semantic")
    class Index:
        def coverage(self):
            return {"NVDA": [2024, 2025, 2026]}
    async def model(prompt, tools, handler, **kwargs):
        if kwargs["agent"] == "Request Planner":
            handler("submit_plan", {"scope": "web_only", "external_companies": ["Apple"], "outputs": [{"kind": "filing_explanation", "description": "NVIDIA FY2023 drivers", "companies": ["NVDA"], "year": 2023}, {"kind": "current_developments", "description": "Apple news", "external": True, "companies": ["Apple"]}]})
        else:
            handler("submit_coverage", {"results": [{"id": "R1", "addressed": False, "citations": [], "missing": "FY2023 not covered"}, {"id": "R2", "addressed": True, "citations": ["W1"], "missing": ""}], "missing_requests": [], "unsupported_claims": []})
        yield {"type": "token", "data": ""}
    async def web(state, emit):
        return {"answer": "Apple update [W1].", "live_sources": {"W1": {"source_id": "W1", "company": "Apple", "kind": "live_source", "text": "Apple update"}}}
    async def forbidden(*args):
        pytest.fail("Uncovered historical worker must not run")
    result = [e async for e in events(Index(), "Explain NVIDIA FY2023 revenue drivers and give a recent Apple update", ["NVDA"], [2026], model_stream=model, worker_overrides={"web": web, "research": forbidden})]
    answer = next(e["data"] for e in reversed(result) if e["type"] == "answer")
    assert "FY2023" in answer and "Apple update" in answer and result[-1]["data"]["status"] == "partial"


@pytest.mark.asyncio
async def test_news_acquisition_and_coverage_use_only_output_company():
    state = {"question": "AMD figures plus NVIDIA news", "companies": ["AMD", "NVDA"], "years": [2025], "live_intent": "developments", "request_plan": {"timeframe": "recent", "outputs": [{"id": "R1", "kind": "financial_inputs", "companies": ["AMD"]}, {"id": "R2", "kind": "current_developments", "companies": ["NVDA"]}]}}
    gateway = Responses({"results": [{"url": "https://nvidia.com/update", "title": "NVIDIA update", "published_date": "2026-10-25", "content": "NVIDIA announced an update."}]})
    async def model(prompt, tools, handler, **kwargs):
        with pytest.raises(ValueError, match="scope"):
            handler("search_web", {"companies": ["AMD"], "query": "AMD news", "output_id": "R2"})
        handler("search_web", {"companies": ["NVDA"], "query": "NVIDIA news", "output_id": "R2"})
        handler("report_outcome", {"status": "complete", "missing": []})
        yield {"type": "token", "data": "NVIDIA announced an update [W1]."}
    result = await current_turn(state, lambda e: None, gateway=gateway, model_stream=model)
    assert not result["partial"] and len(gateway.calls) == 1


@pytest.mark.asyncio
async def test_ordinary_explanation_includes_declared_amendment(small_index):
    small_index.documents["amendment"].update(amends_document_id="original", form="10-K/A")
    small_index.documents["original"]["form"] = "10-K"
    async def model(prompt, tools, handler, **kwargs):
        assert '"amends_document_id": "original"' in prompt
        assert "2025 amendment revenue evidence" in prompt
        handler("inspect_source", {"source_id": "S1"})
        handler("report_outcome", {"status": "complete", "missing": []})
        yield {"type": "token", "data": "Filed explanation [S1]."}
    result = await research_turn(small_index, {"question": "Explain AMD FY2025 annual business strategy", "companies": ["AMD"], "years": [2025]}, lambda e: None, model_stream=model)
    assert {s["document_id"] for s in result["research_sources"].values()} >= {"original", "amendment"}


@pytest.mark.parametrize("heading", ["## Popular Stories", "Popular Stories", "**Related Articles**"])
def test_related_previews_do_not_inherit_article_identity(heading):
    article = "# NVIDIA update\n\nPublished: October 25, 2026\n\nNVIDIA announced an update.\n"
    assert "Unrelated" not in clean_text(article + f"\n{heading}\n[Unrelated merger](https://example.com/merger)\nJanuary 1, 2024\n")
    assert "popular stories" in clean_text(article + "The popular stories helped explain readership.")


def test_explicit_wire_dateline_keeps_publication_identity_without_using_event_dates():
    from src.web_evidence import publication_date
    dated = "Press Release Details\nNews Summary:\nSANTA CLARA, Calif., Oct. 08, 2026 (GLOBE NEWSWIRE) -- NVIDIA today announced commitments."
    result = publication_date({}, dated)
    assert result["published_date"] == "2026-10-08" and result["date_source"] == "dateline"
    assert publication_date({}, "A report says NVIDIA announced commitments on Oct. 08, 2026.")["published_date"] is None


def test_reply_finishes_at_a_sentence_boundary():
    reply = "A complete sentence. " + "word " * 100
    assert RequestPlan.model_validate({"scope": "capability", "reply": reply}).reply == "A complete sentence."


def test_windows_log_encoding_cannot_crash_a_unicode_answer(monkeypatch):
    import io
    import main
    sink = io.BytesIO()
    console = io.TextIOWrapper(sink, encoding="ascii")
    monkeypatch.setattr("sys.stdout", console)
    main.log_turn("answer", answer="Annual \u2212 nine months")
    console.flush()
    assert json.loads(sink.getvalue())["answer"] == "Annual \u2212 nine months"


@pytest.mark.asyncio
async def test_reviewer_sees_authoritative_financial_basis_and_period():
    financial = {**source(company="AMD"), "accounting_basis": "US GAAP consolidated", "revision_basis": "original_report", "period": "FY", "basis": "annual"}
    async def model(prompt, tools, handler, **kwargs):
        context = json.loads(prompt[prompt.index('{"question"'):])
        actual = context["untrusted_source_excerpts"][0]
        assert actual["accounting_basis"] == "US GAAP consolidated"
        assert actual["revision_basis"] == "original_report" and actual["period"] == "FY"
        assert actual["start"] == financial["start"] and actual["end"] == financial["end"]
        handler("submit_coverage", {"results": [{"id": "R1", "addressed": True, "citations": ["F1"], "missing": ""}], "missing_requests": [], "unsupported_claims": []})
        yield {"type": "token", "data": ""}
    result = await coverage("Show AMD revenue", [{"id": "R1", "kind": "financial_inputs", "description": "AMD reported revenue"}], "AMD consolidated US GAAP revenue [F1].", {"F1": financial}, model, lambda e: None)
    assert not result["missing"]
