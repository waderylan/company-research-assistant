"""Fixture verdicts exercise review mechanics, not model entailment accuracy."""

import json

import pytest

from src.claim_grounding import answer_units, review_grounding
from src.generation_context import RoutingContext
from src.provider_policy import route


CONTEXT = RoutingContext(activity_id="grounding", phase="grounding")


def test_grounding_route_uses_evidence_and_output_complexity():
    narrow = RoutingContext(phase='grounding', companies=2, years=2)
    assert route(narrow, agent='Grounding Reviewer', input_bound=12000).provider == 'nebius'
    assert route(narrow, agent='Grounding Reviewer', input_bound=65000).provider == 'nebius'
    assert route(RoutingContext(phase='grounding',output='grounding_large'), agent='Grounding Reviewer', input_bound=12000).provider == 'nebius'


def fixture_model(checks):
    async def model(prompt, tools, handler, **kwargs):
        payload = json.loads(prompt.rsplit("\n", 1)[1])
        assert payload["original_question"] == "Original question"
        assert kwargs["agent"] == "Grounding Reviewer"
        assert kwargs["timeout"] == 65
        assert handler.routing_context == CONTEXT
        value = checks(payload) if callable(checks) else checks
        handler("submit_grounding", value)
        yield {"type": "token", "data": ""}
    return model


def checked(unit, verdict="supported", text="Revenue grew.", sid="W1"):
    return {"unit_id": unit["unit_id"], "verdict": verdict,
            "quotes": [{"source_id": sid, "text": text}] if text else [],
            "reason": "Fixture decision"}


async def review(answer, model, sources=None, **kwargs):
    return await review_grounding("Original question", answer,
                                 sources or {"W1": {"text": "Revenue grew."}},
                                 model, lambda event: None,
                                 routing_context=CONTEXT, **kwargs)


@pytest.mark.asyncio
async def test_fixture_rejection_removes_whole_unit_and_preserves_adjacent_supported_text():
    claim = "The company confirmed the launch."
    evidence = "An analyst suggested the company may launch a product."
    answer = claim + " [W1] Revenue grew. [W1]"
    def checks(payload):
        first, second = payload["answer_units"]
        return {"checks": [checked(first, "unsupported", evidence), checked(second)]}
    result = await review(answer, fixture_model(checks), {"W1": {"text": evidence + " Revenue grew."}})
    assert result["answer"] == "Revenue grew. [W1]"
    assert result["removed_units"][0]["text"] == claim + " [W1]"
    assert not result["complete"] and not result["errors"]


@pytest.mark.asyncio
async def test_headings_table_rows_and_abbreviations_have_stable_removal_offsets():
    answer = "## Confirmed completion\nQualcomm Inc. and the U.S. unit completed the deal. [W1]\n\n| Item | Change |\n| --- | --- |\n| Demand | increased [W1] |\n| Revenue | grew [W1] |"
    units = answer_units(answer)
    assert [u.unit_id for u in units] == [u.unit_id for u in answer_units(answer)]
    assert units[1].text == "Qualcomm Inc. and the U.S. unit completed the deal. [W1]"
    assert all(answer[u.start:u.end] == u.text for u in units)
    def checks(payload):
        return {"checks": [checked(u, "unsupported" if i in (0, 1, 4) else
                                    "supported" if i == 5 else "nonfactual",
                                    "Revenue grew." if i == 5 else "")
                           for i, u in enumerate(payload["answer_units"])]}
    result = await review(answer, fixture_model(checks))
    assert "Qualcomm" not in result["answer"] and "increased" not in result["answer"]
    assert result["answer"] == "| Item | Change |\n| --- | --- |\n\n| Revenue | grew [W1] |"


@pytest.mark.asyncio
@pytest.mark.parametrize("malformed", ["missing", "duplicate", "unknown", "schema", "no_submission"])
async def test_invalid_or_missing_review_reports_failure_and_keeps_no_unverified_claim(malformed):
    def checks(payload):
        row = checked(payload["answer_units"][0])
        if malformed == "missing":
            return {"checks": []}
        if malformed == "duplicate":
            return {"checks": [row, row]}
        if malformed == "unknown":
            return {"checks": [{**row, "unit_id": "U9999"}]}
        return {"checks": [{**row, "verdict": "probably"}]}
    async def absent(*args, **kwargs):
        yield {"type": "token", "data": "No tool submission"}
    result = await review("Revenue grew. [W1]", absent if malformed == "no_submission" else fixture_model(checks))
    assert result["answer"] == "" and not result["complete"]
    assert result["errors"] and len(result["removed_units"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(("verdict", "quotes"), [
    ("supported", []),
    ("supported", [{"source_id": "W1", "text": "Revenue doubled."}]),
    ("supported", [{"source_id": "W9", "text": "Revenue grew."}]),
    ("supported", [{"source_id": "W1", "text": "   "}]),
    ("nonfactual", []),
])
async def test_unverifiable_supported_or_cited_nonfactual_unit_is_removed(verdict, quotes):
    def checks(payload):
        units = payload["answer_units"]
        return {"checks": [{**checked(units[0]), "verdict": verdict, "quotes": quotes},
                           checked(units[1])]}
    result = await review("Revenue doubled. [W1] Revenue grew. [W1]", fixture_model(checks))
    assert result["answer"] == "Revenue grew. [W1]"
    assert result["errors"] and not result["complete"]


@pytest.mark.asyncio
async def test_exact_quotes_accept_observation_whitespace_and_preserve_calculation_lineage_and_artifacts():
    answer = "Growth was 25%. [C1]\nThe event was announced. [W1]\nDownload CSV.\nRequest window: October 1 to October 20."
    sources = {"C1": {"text": "Growth: 25 %; delta / baseline", "source_ids": ["F1"]},
               "F1": {"text": "Revenue was 100."},
               "W1": {"text": "Search snippet", "observations": [{"snapshot_id": "immutable", "text": "The event\nwas announced."}]}}
    def checks(payload):
        assert {s["source_id"] for s in payload["untrusted_sources"]} == {"C1", "F1", "W1", "REQUEST_CONTEXT"}
        units = payload["answer_units"]
        return {"checks": [checked(units[0], text="Growth: 25 %; delta / baseline", sid="C1"),
                           checked(units[1], text="The event was announced."),
                           checked(units[2], "nonfactual", ""),
                           checked(units[3], text="October 1 to October 20", sid="REQUEST_CONTEXT")]}
    result = await review(answer, fixture_model(checks), sources,
                          trusted_context={"window": "October 1 to October 20"})
    assert result["answer"] == answer and result["complete"]


@pytest.mark.asyncio
async def test_complete_risk_tail_is_preserved_and_source_limits_are_explicit():
    tail = "The risk now applies to additional products."
    source = {"section": "risk_factors", "complete_section": True,
              "text": "Earlier risk wording. " * 2000 + tail}
    def checks(payload):
        assert payload["untrusted_sources"][0]["text"].endswith(tail)
        return {"checks": [checked(payload["answer_units"][0], text=tail, sid="S1")]}
    result = await review("The risk covers more products. [S1]", fixture_model(checks), {"S1": source})
    assert result["complete"]
    source["complete_section"] = False
    result = await review("The risk covers more products. [S1]", fixture_model(
        lambda payload: {"checks": [checked(payload["answer_units"][0], text="Earlier risk wording.", sid="S1")]}), {"S1": source})
    assert result["limits"] and not result["complete"]


@pytest.mark.asyncio
async def test_oversized_complete_risk_evidence_fails_explicitly_without_model_call():
    async def forbidden(*args, **kwargs):
        raise AssertionError("Oversized input must not call the model")
        yield
    result = await review("Risk is absent. [S1]", forbidden,
                          {"S1": {"section": "risk_factors", "complete_section": True, "text": "risk " * 170000}})
    assert not result["complete"] and not result["answer"]
    assert "complete risk evidence was not truncated" in result["errors"][0]


@pytest.mark.asyncio
async def test_one_corrective_call_repairs_only_invalid_quotes_and_keeps_initial_rejection():
    calls = []
    answer = "Revenue grew. [W1]\nThe company confirmed the launch. [W1]\nDemand rose. [W1]"
    def checks(payload):
        calls.append(payload)
        units = payload["answer_units"]
        if len(calls) == 1:
            return {"checks": [checked(units[0], text="Revenue... grew."),
                               checked(units[1], "unsupported", ""),
                               checked(units[2], text="Demand rose.")]}
        assert payload["required_unit_ids"] == ["U0001"]
        assert "exact" in payload["correction_issues"]["U0001"]
        assert payload["locked_unsupported_ids"] == ["U0002"]
        assert len(units) == 3 and payload["untrusted_sources"]
        return {"checks": [checked(units[0])]}
    result = await review(answer, fixture_model(checks), {"W1": {"text": "Revenue grew. Demand rose."}})
    assert len(calls) == 2
    assert result["answer"] == "Revenue grew. [W1]\n\nDemand rose. [W1]"
    assert result["removed_units"][0]["unit_id"] == "U0002"
    assert result["trace"]["repair"]["recovered_ids"] == ["U0001"]
    assert not result["errors"] and not result["complete"]


@pytest.mark.asyncio
async def test_valid_quote_repair_can_complete_with_a_record_of_the_initial_failure():
    calls = 0
    def checks(payload):
        nonlocal calls
        calls += 1
        return {"checks": [checked(payload["answer_units"][0], text="Revenue grew." if calls == 2 else "Revenue increased.")]}
    result = await review("Revenue grew. [W1]", fixture_model(checks))
    assert calls == 2 and result["complete"]
    assert result["trace"]["repair"]["attempted"]
    assert result["trace"]["repair"]["issues"] and not result["errors"]


@pytest.mark.asyncio
async def test_corrective_call_cannot_reintroduce_an_initially_rejected_unit():
    calls = 0
    def checks(payload):
        nonlocal calls
        calls += 1
        units = payload["answer_units"]
        if calls == 1:
            return {"checks": [checked(units[0], "unsupported", ""),
                               checked(units[1], text="Revenue ... grew.")]}
        # Even exact proof cannot override a locked rejection through this call.
        return {"checks": [checked(units[0]), checked(units[1])]}
    result = await review("Revenue doubled. [W1]\nRevenue grew. [W1]", fixture_model(checks))
    assert calls == 2 and not result["answer"] and not result["complete"]
    assert result["checks"][0]["verdict"] == "unsupported"
    assert result["errors"] and len(result["removed_units"]) == 2


@pytest.mark.asyncio
async def test_repeated_invalid_quote_is_rejected_after_two_calls():
    calls = 0
    def checks(payload):
        nonlocal calls
        calls += 1
        return {"checks": [checked(payload["answer_units"][0], text="Revenue ... grew.")]}
    result = await review("Revenue grew. [W1]", fixture_model(checks))
    assert calls == 2 and not result["answer"] and not result["complete"]
    assert result["errors"] and result["trace"]["repair"]["failed_ids"] == ["U0001"]


@pytest.mark.asyncio
async def test_untrusted_factual_bold_heading_and_table_body_cannot_pass_as_nonfactual():
    answer = "**Not yet realized outcomes**\nFrom the filings:\n| Item | Status |\n| --- | --- |\n| Effect | unrealized |"
    units = answer_units(answer)
    assert [u.kind for u in units] == ["heading", "heading", "table_header", "table_separator", "table_row"]
    calls = 0
    def checks(payload):
        nonlocal calls
        calls += 1
        if calls == 2:
            assert set(payload["required_unit_ids"]) == {"U0001", "U0005"}
        return {"checks": [checked(unit, "nonfactual", "") for unit in payload["answer_units"]
                           if unit["unit_id"] in payload["required_unit_ids"]]}
    result = await review(answer, fixture_model(checks), trusted_context={"structural_headings": ["From the filings:"]})
    assert calls == 2 and not result["complete"]
    assert {unit["unit_id"] for unit in result["removed_units"]} == {"U0001", "U0005"}
    assert result["answer"] == "From the filings:\n| Item | Status |\n| --- | --- |"
