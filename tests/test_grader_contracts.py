"""Cross-layer regressions for observed grader failures; no provider calls."""
import asyncio
import json

import httpx
import pytest

from main import app, TurnServices, turn_services
from src.research_workflow import events
from tests.test_quant import observation


@pytest.mark.asyncio
async def test_three_supported_years_reach_real_quant_and_check_adjacent_growth(monkeypatch, tmp_path):
    dates = {2024: ('2023-01-30','2024-01-28'), 2025: ('2024-01-29','2025-01-26'), 2026: ('2025-01-27','2026-01-25')}
    class Index:
        def coverage(self):
            return {'NVDA': list(dates)}
    class Store:
        path = tmp_path
        def query(self, companies, years, *, metrics, period, basis):
            return {'observations': [observation({2024:10,2025:20,2026:30}[y], year=y, company='NVDA',
                start=dates[y][0], end=dates[y][1], fiscal_start=dates[y][0], fiscal_end=dates[y][1]) for y in years], 'gaps': []}
    roles = []
    async def model(prompt, tools, handler, **kwargs):
        roles.append(kwargs['agent'])
        if kwargs['agent'] == 'Financial Data':
            # Deliberately invalid prose exercises recovery of the actual inputs.
            yield {'type':'token','data':'Unregistered figure [F99].'}
        else:
            handler('run_analysis', {'code': "results=[{'label':'First adjacent growth','kind':'growth','inputs':['F2','F1'],'value':(values['F2']/values['F1']-1)*100},{'label':'Second adjacent growth','kind':'growth','inputs':['F3','F2'],'value':(values['F3']/values['F2']-1)*100}]"})
            handler('report_outcome', {'status':'complete','missing':[]})
            yield {'type':'token','data':'Adjacent growth is 100% [C1] and 50% [C2].'}
    monkeypatch.setenv('QUANT_ARTIFACT_DIR', str(tmp_path/'quant'))
    monkeypatch.setattr(app.state, 'index', Index(), raising=False)
    monkeypatch.setattr(app.state, 'financials', Store(), raising=False)
    monkeypatch.setattr(app.state, 'turns', asyncio.Semaphore(2), raising=False)
    app.dependency_overrides[turn_services] = lambda: TurnServices(model_stream=model)
    try:
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://fixture') as client:
            response = await client.post('/api/chat',json={'question':'Calculate NVIDIA FY2024, FY2025 and FY2026 revenue growth.', 'companies':['NVDA'],'years':list(dates)})
        assert response.status_code == 200
        payloads = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith('data: ')]
        assert payloads[-1]['status'] == 'completed'
        sources = next(p for p in reversed(payloads) if isinstance(p,list))
        assert {float(s['value']) for s in sources if s['source_id'].startswith('C')} == {100,50}
        assert {tuple(s['source_ids']) for s in sources if s['source_id'].startswith('C')} == {('F1','F2'),('F2','F3')}
        assert roles == ['Financial Data','Financial Analysis / Quant']
    finally:
        app.dependency_overrides.pop(turn_services,None)


@pytest.mark.asyncio
@pytest.mark.parametrize('tier', ['redirect','clarification'])
async def test_scope_only_plan_does_not_require_invented_research(monkeypatch, tier):
    monkeypatch.setenv('REQUEST_PLANNER','semantic')
    class Index:
        def coverage(self): return {'QCOM':[2025]}
    async def model(prompt, tools, handler, **kwargs):
        assert kwargs['agent'] == 'Request Planner'
        handler('submit_plan',{'scope_tier':tier,'scope_reason':'No research task can be scoped','outputs':[], 'timeframe':'recent','start_date':None,'end_date':None})
        yield {'type':'token','data':''}
    captured = [e async for e in events(Index(),'An unresolved request',['QCOM'],[2025],model_stream=model)]
    assert not any(e['type']=='trace' and e['data'].get('node')=='planner_failure' for e in captured)
    assert captured[-1]['data']['status'] == ('needs_clarification' if tier=='clarification' else 'coverage_gap')


@pytest.mark.asyncio
async def test_capability_discussion_of_prices_is_not_a_price_request(monkeypatch):
    monkeypatch.setenv('REQUEST_PLANNER','semantic')
    class Index:
        def coverage(self): return {'QCOM':[2025]}
    async def model(prompt, tools, handler, **kwargs):
        assert kwargs['agent']=='Request Planner'
        handler('submit_plan',{'outputs':[{'kind':'capabilities','description':'Describe support for calculations and prices'}], 'timeframe':'recent','start_date':None,'end_date':None})
        yield {'type':'token','data':''}
    captured=[e async for e in events(Index(),'Which features include stock prices and calculations?',['QCOM'],[2025],model_stream=model)]
    assert captured[-1]['data']['status']=='completed'
    assert 'No verified answer is available' not in next(e['data'] for e in reversed(captured) if e['type']=='answer')


@pytest.mark.asyncio
async def test_final_grounding_can_reject_a_claim_that_coverage_missed(monkeypatch):
    monkeypatch.setenv('REQUEST_PLANNER','semantic')
    monkeypatch.setenv('ANSWER_GROUNDING','on')
    class Index:
        def coverage(self): return {'QCOM':[2025]}
    async def model(prompt, tools, handler, **kwargs):
        if kwargs['agent']=='Request Planner':
            handler('submit_plan',{'outputs':[{'kind':'filing_explanation','description':'Explain demand'}], 'timeframe':'recent','start_date':None,'end_date':None})
        elif kwargs['agent']=='Answer Reviewer':
            handler('submit_coverage',{'results':[{'id':'R1','addressed':True,'citations':['S1'],'missing':''}], 'missing_requests':[],'unsupported_claims':[]})
        else:
            payload=json.loads(prompt.rsplit('\n',1)[1])
            handler('submit_grounding',{'checks':[{'unit_id':u['unit_id'],
                'verdict':'supported' if u['text'].startswith('Demand') else 'unsupported',
                'quotes':[{'source_id':'S1','text':'Demand grew.'}] if u['text'].startswith('Demand') else [],
                'reason':'Fixture verdict, not a live semantic accuracy measurement'} for u in payload['answer_units']]})
        yield {'type':'token','data':''}
    async def research(state,emit):
        return {'answer':'Demand grew. [S1]\n\nThe company confirmed a launch. [S1]',
            'research_sources':{'S1':{'source_id':'S1','kind':'filing_passage','company':'QCOM','text':'Demand grew.','text_sha256':'a'*64}}}
    captured=[e async for e in events(Index(),'Explain Qualcomm demand',['QCOM'],[2025],model_stream=model,worker_overrides={'research':research})]
    answer=next(e['data'] for e in reversed(captured) if e['type']=='answer')
    assert 'Demand grew.' in answer and 'confirmed a launch' not in answer
    assert captured[-1]['data']['status']=='partial'
