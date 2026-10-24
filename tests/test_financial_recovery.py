"""Replace rejected financial drafts with immutable scoped financial facts."""

import asyncio
from copy import deepcopy

import pytest

from src.financial_workflow import financial_turn


def observation(metric="revenue", value=123, **overrides):
    return {
        "observation_id": metric,
        "company": "AMD", "fiscal_year": 2025, "period": "FY", "basis": "annual",
        "start": "2024-12-29", "end": "2025-12-27", "metric": metric,
        "value": value, "unit": "USD", "status": "available",
        "revision_basis": "original_report", "accession": "fixture-original",
        "evidence_kind": "synthetic", "warnings": ["Synthetic test input"],
        **overrides,
    }


class Store:
    def __init__(self, rows):
        self.rows = rows

    def query(self, companies, years, *, metrics, period, basis):
        rows = deepcopy([row for row in self.rows if row["company"] in companies
                         and row["fiscal_year"] in years and row["metric"] in metrics
                         and row["period"] == period and row["basis"] == basis])
        return {"observations": [r for r in rows if r["status"] == "available"],
                "gaps": [r for r in rows if r["status"] != "available"]}


def state(**overrides):
    return {"question": "Show reported revenue and operating income",
            "companies": ["AMD"], "years": [2025], **overrides}


@pytest.mark.asyncio
@pytest.mark.parametrize("prose", ["", "Revenue rose dramatically F1.", "Fabricated amount [F99]."])
async def test_rejected_narrative_preserves_original_inputs_and_replaces_streamed_draft(prose):
    rows = [observation(), observation("operating_income", -17)]

    async def model(prompt, schema, handler, **kwargs):
        # A model-visible tool result cannot rewrite the recovery snapshot.
        handler("inspect_observation", {"source_id": "F1"})["value"] = 999999
        yield {"type": "tool", "data": {"name": "inspect_observation"}}
        yield {"type": "token", "data": prose}
        yield {"type": "answer", "data": prose}

    events = []
    result = await financial_turn(Store(rows), state(), events.append, model_stream=model)
    assert not result["partial"] and not result.get("error")
    assert [row["value"] for row in result["financial_sources"].values()] == [123, -17]
    answer = result["answer"]
    assert "123 USD" in answer and "-17 USD" in answer
    assert "2024-12-29 through 2025-12-27" in answer and "FY / annual" in answer
    assert "AMD" in answer and "2025" in answer and "Synthetic test input" in answer
    assert "[F1]" in answer and "[F2]" in answer
    assert all(part not in answer for part in ("Fabricated", "dramatically", "F99", "999999"))
    published = [e["data"] for e in events if e["type"] in ("token", "answer")]
    assert published == [prose, prose, answer]
    assert [e for e in events if e["type"] == "answer"][-1]["data"] == answer
    assert next(e["data"] for e in events if e["type"] == "trace") == result["recovery"]
    assert result["recovery"]["reason"] == "invalid_observation_citations_or_tool_use"


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["complete", "partial"])
async def test_recovery_preserves_missing_conflicting_and_reported_gaps_in_handoff(status):
    conflict = observation("operating_income", -4, status="conflicting")
    # A partial query result must not silently make the selected metrics complete.
    prefetch = [{"period": "FY", "basis": "annual",
                 "metrics": ["revenue", "operating_income", "net_income"]}]

    async def model(prompt, schema, handler, **kwargs):
        handler("report_outcome", {"status": status, "missing": ["Original conflict requires resolution"] if status == "partial" else []})
        yield {"type": "token", "data": "Invalid handoff [F99]."}

    events = []
    result = await financial_turn(Store([observation(), conflict]), state(partial=True, missing_outputs=["Earlier unresolved output"]), events.append,
                                  model_stream=model, emit_answer=False, prefetch=prefetch)
    assert result["partial"] and result["recovery"]["status"] == "partial"
    assert result["financial_sources"]["F2"]["status"] == "conflicting"
    assert "conflicting" in result["answer"] and "ineligible for arithmetic" in result["answer"]
    assert any("missing financial input: AMD 2025 FY annual net_income" == gap for gap in result["missing_outputs"])
    assert any("conflicting financial input:" in gap for gap in result["missing_outputs"])
    assert result["reported_missing_outputs"] == (["Original conflict requires resolution"] if status == "partial" else [])
    assert "Earlier unresolved output" in result["missing_outputs"]
    assert not any(e["type"] in ("token", "answer", "sources") for e in events)


@pytest.mark.asyncio
async def test_outcome_without_observation_tool_use_recovers_even_with_valid_citation():
    async def model(prompt, schema, handler, **kwargs):
        handler("report_outcome", {"status": "complete", "missing": []})
        yield {"type": "tool", "data": {"name": "report_outcome"}}
        yield {"type": "token", "data": "Discarded narrative [F1]."}

    result = await financial_turn(Store([observation()]), state(question="Show revenue"),
                                  lambda event: None, model_stream=model)
    assert not result["partial"] and "Discarded narrative" not in result["answer"]
    assert result["recovery"]["source_ids"] == ["F1"]


@pytest.mark.asyncio
async def test_valid_direct_answer_streams_tokens_before_generation_finishes():
    events = []

    async def model(prompt, schema, handler, **kwargs):
        handler("inspect_observation", {"source_id": "F1"})
        handler("report_outcome", {"status": "complete", "missing": []})
        yield {"type": "tool", "data": {"name": "inspect_observation"}}
        yield {"type": "token", "data": "Revenue [F1]"}
        assert events[-1] == {"type": "token", "data": "Revenue [F1]"}
        yield {"type": "token", "data": "."}

    result = await financial_turn(Store([observation()]), state(question="Show revenue"),
                                  events.append, model_stream=model)
    assert result["answer"] == "Revenue [F1]." and not result.get("recovery")
    assert [e["data"] for e in events if e["type"] == "token"] == ["Revenue [F1]", "."]


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [RuntimeError("private transport detail"), TimeoutError()])
async def test_bounded_generation_exception_recovers_without_exposing_error_text(error):
    async def model(*args, **kwargs):
        yield {"type": "token", "data": "Unfinished narrative"}
        raise error

    events = []
    result = await financial_turn(Store([observation()]), state(question="Show revenue"),
                                  events.append, model_stream=model)
    assert not result["partial"] and result["financial_sources"]["F1"]["value"] == 123
    assert result["recovery"]["reason"] == "model_exception:" + type(error).__name__
    assert "private transport detail" not in str(events)
    assert [e for e in events if e["type"] == "answer"][-1]["data"] == result["answer"]
    assert "Unfinished narrative" not in result["answer"]


@pytest.mark.asyncio
async def test_cancellation_propagates_without_recovery():
    async def model(*args, **kwargs):
        yield {"type": "token", "data": "Unfinished narrative"}
        raise asyncio.CancelledError()

    events = []
    with pytest.raises(asyncio.CancelledError):
        await financial_turn(Store([observation()]), state(question="Show revenue"),
                             events.append, model_stream=model)
    assert not any(e["type"] in ("answer", "trace") for e in events)
