"""Explicit quote coverage and scoped navigation of sparse filed facts."""
import pytest

from src.request_plan import coverage, decompose, quotation_gaps
from src.research_workflow import ResearchTools, research_turn
from src.source_collection import digest
from tests.test_research import small_index


SOURCES = {
    "S1": {"company": "QCOM", "fiscal_year": 2024, "version": "original", "text": "A supply interruption could delay customer deliveries."},
    "S2": {"company": "QCOM", "fiscal_year": 2025, "version": "original", "text": "A supply interruption could prevent completion of customer systems."},
}
OUTPUT = {"id": "R1", "kind": "risk_changes", "description": "Compare and quote both years", "quote_requirements": [
    {"company": "QCOM", "fiscal_year": year, "version": None} for year in (2024, 2025)]}


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", [
    'The old warning remains relevant [S1]. "A supply interruption could prevent completion of customer systems." [S2]',
    '"Invented older wording about customer deliveries." [S1]\n\n"A supply interruption could prevent completion of customer systems." [S2]',
    '"…" [S1]\n\n"A supply interruption could prevent completion of customer systems." [S2]',
    '"A supply interruption could delay customer deliveries." [S2]\n\n"A supply interruption could prevent completion of customer systems." [S2] [S1]',
])
async def test_reviewer_cannot_pass_missing_invented_or_miscited_older_quote(answer):
    async def model(prompt, tools, handler, **kwargs):
        handler("submit_coverage", {"results": [{"id": "R1", "addressed": True, "citations": ["S1", "S2"], "missing": ""}], "missing_requests": [], "unsupported_claims": []})
        yield {"type": "token", "data": ""}
    result = await coverage("Compare and quote both years", [OUTPUT], answer, SOURCES, model, lambda e: None)
    assert not result["results"][0]["addressed"]
    assert "QCOM FY2024" in result["missing"][0]


def test_quote_verification_preserves_period_version_and_literal_wording():
    answer = '> A supply interruption could delay\n> customer deliveries. [S1]\n\nFY2025: “A supply interruption could prevent completion of customer systems.” [S2]'
    assert not quotation_gaps(OUTPUT, answer, SOURCES)
    assert quotation_gaps(OUTPUT, answer.replace("delay", "accelerate"), SOURCES)
    amended = {**OUTPUT, "quote_requirements": [{"company": "QCOM", "fiscal_year": 2025, "version": "amendment"}]}
    assert quotation_gaps(amended, answer, SOURCES)
    assert not quotation_gaps({"kind": "risk_changes"}, "An ordinary paraphrase [S1].", SOURCES)
    abbreviated = '"A supply interruption … customer deliveries." [S1]\n\n"A supply interruption ... completion of customer systems." [S2]'
    assert not quotation_gaps(OUTPUT, abbreviated, SOURCES)
    assert quotation_gaps(OUTPUT, abbreviated.replace("customer deliveries", "invented deliveries"), SOURCES)


@pytest.mark.asyncio
async def test_planner_preserves_quotation_and_fact_lookup_contracts():
    async def model(prompt, tools, handler, **kwargs):
        handler("submit_plan", {"outputs": [
            {"kind": "filing_explanation", "description": "Quote deferred revenue in each filing", "companies": ["QCOM"], "lookup_terms": ["deferred revenue"], "quote_requirements": OUTPUT["quote_requirements"]}], "needs_prior_year": True})
        yield {"type": "token", "data": ""}
    plan = await decompose({"question": "Quote deferred revenue in both Qualcomm annual filings", "companies": ["QCOM"], "years": [2024, 2025]}, model, lambda e: None)
    assert plan["outputs"][0]["quote_requirements"] == OUTPUT["quote_requirements"]
    assert plan["outputs"][0]["lookup_terms"] == ["deferred revenue"]


@pytest.mark.asyncio
async def test_explicit_both_years_survives_a_planner_omitting_optional_quote_fields():
    async def model(prompt, tools, handler, **kwargs):
        handler("submit_plan", {"outputs": [{"kind": "risk_changes", "description": "Compare risks"}], "needs_prior_year": True})
        yield {"type": "token", "data": ""}
    state = {"question": "Compare Qualcomm FY2024 and FY2025 risks. Quote both versions.", "companies": ["QCOM"], "years": [2025]}
    plan = await decompose(state, model, lambda e: None)
    assert plan["outputs"][0]["quote_requirements"] == OUTPUT["quote_requirements"]
    state["question"] = "Compare Qualcomm FY2024 and FY2025 risks with citations, no quotations."
    plan = await decompose(state, model, lambda e: None)
    assert not plan["outputs"][0]["quote_requirements"]


@pytest.mark.asyncio
@pytest.mark.parametrize("quote_both", [False, True])
@pytest.mark.parametrize("companies", [["AMD"], ["AMD", "NVDA"]])
async def test_risk_tool_selection_and_worker_completion_honor_quote_constraints(quote_both, companies):
    from src.risk_summary import risk_turn
    from tests.test_risk_summary import RiskIndex
    async def model(prompt, schemas, handler, **kwargs):
        schema = next(s for s in schemas if s["name"] == "record_risk_change")
        assert "added" not in schema["inputSchema"]["properties"]["classification"]["enum"]
        comparison = next(iter(handler.comparisons.values()))
        pair = next(p for p in comparison["pairs"] if p["alignment"] == "exact")
        with pytest.raises(ValueError, match="quotations from both"):
            handler("record_risk_change", {"classification": "added"})
        handler("record_risk_change", {"classification": "relocated", "before": pair["before"], "after": pair["after"], "rationale": "The exact paragraph moved after the other subject."})
        handler("report_outcome", {"status": "complete", "missing": []})
        before, after = (handler.sources[pair[k]] for k in ("before", "after"))
        yield {"type": "token", "data": (f'FY2024: "{before["text"]}" [{pair["before"]}]\n\n' if quote_both else f'Prior wording [{pair["before"]}].\n\n') + f'FY2025: "{after["text"]}" [{pair["after"]}]'}
    index = RiskIndex()
    for company in companies[1:]:
        for year in (2024, 2025):
            key = f"{company}-{year}"
            index.documents[key] = {**index.documents[str(year)], "company": company, "document_id": key}
            index.texts[key] = index.texts[str(year)]
    requirements = [{"company": company, "fiscal_year": year} for company in companies for year in (2024, 2025)]
    state = {"question": "Compare one risk and quote both years", "companies": companies, "years": [2024, 2025], "request_plan": {"outputs": [{"kind": "risk_changes", "quote_requirements": requirements}]}}
    result = await risk_turn(index, state, lambda e: None, model_stream=model)
    assert result["partial"] is not quote_both
    if not quote_both:
        assert any("AMD FY2024" in gap for gap in result["missing_outputs"])


@pytest.mark.parametrize("label", ["Accrued warranty obligations", "Deferred subscription revenue"])
@pytest.mark.asyncio
async def test_sparse_fact_lookup_keeps_headers_scope_and_existing_chunk_identity(small_index, label):
    index = small_index
    text = "Statements of financial position\n| 2025 | 2024\n| USD thousands\n" + "Neighboring assets | 91 | 82\n" * 30 + f"{label} | 67 | 54\nEnd of table."
    start = text.index(label)
    doc = {**index.documents["original"], "document_id": "table", "form": "10-K", "extraction": {"text_path": "table.txt", "text_sha256": digest(text.encode())}}
    index.documents["table"] = doc
    (index.corpus / "table.txt").write_bytes(text.encode())
    meta = {"company": "AMD", "fiscal_year": 2025, "form": "10-K", "version": "original", "document_id": "table", "start": start, "end": start + len(label) + 10, "text_sha256": doc["extraction"]["text_sha256"], "section": "other"}
    index.collection().add(ids=["table-row"], documents=[text[meta["start"]:meta["end"]]], metadatas=[meta], embeddings=[[1., 0., 0.]])
    tools = ResearchTools(index, ["AMD"], [2025])
    raw = {"chunk_id": "table-row", "text": text[meta["start"]:meta["end"]], **meta}
    tools.register([raw])  # A semantic hit can precede a richer literal lookup.
    result = tools("find_source_text", {"phrase": label.lower(), "form": "10-K"})["sources"]
    assert len(result) == 1 and result[0]["source_id"] == "S1" and result[0]["chunk_id"] == "table-row"
    assert "USD thousands" in result[0]["context"] and "2025 | 2024" in result[0]["context"]
    assert not index.find_text(label, ["NVDA"], [2025])
    assert not index.find_text(label, ["AMD"], [2024])
    assert not index.find_text(label, ["AMD"], [2025], version="amendment")
    assert not index.find_text(label, ["AMD"], [2025], document_ids=[])
    with pytest.raises(ValueError, match="scope"):
        tools("find_source_text", {"phrase": label, "company": "NVDA"})
    async def model(prompt, schemas, handler, **kwargs):
        assert label in prompt and "USD thousands" in prompt  # Lookup precedes generation.
        found = handler("find_source_text", {"phrase": label})["sources"][0]
        handler("report_outcome", {"status": "complete", "missing": []})
        yield {"type": "token", "data": f"Reported {label}: 67 thousand USD [{found['source_id']}]."}
    state = {"question": f"Show {label} from the annual filing", "companies": ["AMD"], "years": [2025], "request_plan": {"outputs": [{"kind": "filing_explanation", "description": label, "companies": ["AMD"], "year": 2025, "lookup_terms": [label]}]}}
    result = await research_turn(index, state, lambda e: None, model_stream=model)
    assert result["citation_verified"] and not result["partial"]
    assert any("USD thousands" in s.get("context", "") for s in result["research_sources"].values())
