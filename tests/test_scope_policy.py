"""Prevent wrong-issuer answers and unintended paid risk acquisition."""
import pytest

from src.research_workflow import events
from src.scope_policy import WEB_LABEL


class Index:
    def coverage(self):
        return {"QCOM": [2025]}


@pytest.mark.asyncio
@pytest.mark.parametrize("tier,question,companies", [
    ("web_only", "Research recent announcements for a public company outside the index.", ["Unindexed Public Issuer"]),
    ("redirect", "Explain a task outside company research.", []),
    ("clarification", "How did the prior comparison turn out?", []),
])
async def test_scope_never_substitutes_selected_issuer(monkeypatch, tier, question, companies):
    monkeypatch.setenv("REQUEST_PLANNER", "semantic")
    workers = []
    async def model(prompt, tools, handler, **kwargs):
        if kwargs['agent'] == 'Request Planner':
            handler('submit_plan', {'scope_tier': tier, 'scope_reason': 'Semantic scope classification',
                'web_companies': companies, 'outputs': [{'kind': 'current_developments', 'description': question}],
                'timeframe': 'recent', 'start_date': None, 'end_date': None})
        else:
            handler('submit_coverage', {'results': [{'id': 'R1', 'addressed': False, 'citations': [], 'missing': 'No dated web evidence'}], 'missing_requests': [], 'unsupported_claims': []})
        yield {'type': 'token', 'data': ''}
    async def current(state, emit):
        workers.append(state)
        return {'answer': 'Live search is temporarily unavailable.', 'partial': True, 'live_sources': {}}
    result = [e async for e in events(Index(), question, ['QCOM'], [2025], model_stream=model, worker_overrides={'current': current})]
    trace = next(e['data'] for e in result if e['type'] == 'trace' and e['data'].get('node') == 'scope_tier')
    assert trace['tier'] == tier
    if tier == 'web_only':
        assert len(workers) == 1 and workers[0]['companies'] == companies
        assert next(e['data'] for e in reversed(result) if e['type'] == 'answer').startswith(WEB_LABEL)
    else:
        assert not workers
        assert result[-1]['data']['status'] == ('needs_clarification' if tier == 'clarification' else 'coverage_gap')


def test_risk_search_requires_opt_in(monkeypatch):
    from src.risk_live import RiskLiveChecks
    from tests.test_risk_live import setup, finding
    state, risks, gateway = setup(monkeypatch)
    monkeypatch.delenv('RISK_LIVE_CHECK')
    result = RiskLiveChecks(state, risks, gateway).check(finding(risks))
    assert result['status'] == 'skipped' and not gateway.calls


@pytest.mark.asyncio
async def test_planner_failure_cannot_answer_for_the_wrong_issuer(monkeypatch):
    monkeypatch.setenv('REQUEST_PLANNER', 'semantic')
    async def model(*args, **kwargs):
        raise TimeoutError('fixture planner outage')
        yield
    async def forbidden(*args, **kwargs):
        pytest.fail('Unverified scope must not dispatch a filing worker')
    result = [e async for e in events(Index(), 'Research an issuer outside the selected corpus', ['QCOM'], [2025], model_stream=model, worker_overrides={'research': forbidden, 'data': forbidden})]
    assert any(e['type'] == 'trace' and e['data'].get('node') == 'planner_failure' for e in result)
    assert result[-1]['data']['status'] == 'needs_clarification'


@pytest.mark.asyncio
async def test_calendar_web_year_does_not_reject_supported_filing_year(monkeypatch):
    monkeypatch.setenv('REQUEST_PLANNER', 'semantic')
    calls = []
    async def model(prompt, tools, handler, **kwargs):
        if kwargs['agent'] == 'Request Planner':
            handler('submit_plan', {'outputs': [
                {'kind': 'filing_explanation', 'description': 'Explain QCOM FY2025 business'},
                {'kind': 'unsupported', 'description': 'Events in calendar 2035 are in the future'}],
                'timeframe': 'specified', 'start_date': '2035-01-01', 'end_date': '2035-12-31'})
        else:
            raise TimeoutError('Review fixture intentionally unavailable')
        yield {'type': 'token', 'data': ''}
    async def research(state, emit):
        calls.append(state['years'])
        return {'answer': 'Historical task preserved; no future events established.', 'research_sources': {}}
    result = [e async for e in events(Index(), 'Explain QCOM FY2025 and calendar 2035 developments', ['QCOM'], [2025], model_stream=model, worker_overrides={'research': research})]
    assert calls == [[2025]]
    assert not any(e['type'] == 'answer' and 'Select the requested years' in e['data'] for e in result)
