"""Real Chromium activity state, timing, source inspection and cancellation."""

import pytest

from tests.test_markdown import page


@pytest.mark.asyncio
async def test_repeated_invocations_keep_timing_selection_and_sources_in_sync(page):
    await page.evaluate("""() => {
      activity.start();
      event('activity', {id:'worker-1', agent:'Filings Research', status:'running', task:'Inspect filing', elapsed_ms:100});
      event('trace', {agent:'Filings Research',provider:'Local subscription',model:'fixture-model'});
      event('tool', {name:'inspect_source'});
      event('activity', {id:'worker-1', agent:'Filings Research', status:'completed', elapsed_ms:1100});
      event('activity', {id:'worker-2', agent:'Filings Research', status:'running', task:'Follow-up <script>bad()</script>', elapsed_ms:1100});
      event('activity', {id:'worker-2', agent:'Filings Research', status:'partial', elapsed_ms:3100, sources:[{source_id:'S2',kind:'filing_passage',inspection_url:'/api/sources/recorded'}]});
      event('complete', {status:'partial'});
    }""")
    calls = page.locator('.agent-call')
    assert await calls.count() == 2
    assert await calls.locator('.agent-duration').all_text_contents() == ['1.0s', '2.0s']
    assert await calls.locator('.agent-status').all_text_contents() == ['Complete', 'Evidence gap']
    await page.locator('#timeline summary').click()
    bars = page.locator('.timeline-bar')
    assert await bars.count() == 2
    assert await bars.nth(1).evaluate('e => parseFloat(e.style.left)') == pytest.approx(1100/3100*100, abs=1)
    assert await bars.nth(0).evaluate('e => getComputedStyle(e).backgroundColor') == await bars.nth(1).evaluate('e => getComputedStyle(e).backgroundColor')
    await page.get_by_role('button', name='Filings Research, Evidence gap', exact=True).click()
    assert await calls.nth(1).get_attribute('aria-expanded') == 'true'
    assert 'Follow-up <script>bad()</script>' in await page.locator('#agent-details').inner_text()
    assert not await page.locator('#agent-details script').count()
    await page.locator('.activity-source').click()
    await page.wait_for_function("document.getElementById('passage').textContent.includes('150.25')")
    await calls.nth(0).click()
    assert 'fixture-model' in await page.locator('#agent-details').inner_text()
    assert 'inspect_source' in await page.locator('#agent-details').inner_text()
    await calls.nth(0).focus()
    await page.evaluate("event('activity', {id:'review',agent:'Answer Reviewer',status:'running',elapsed_ms:3100})")
    assert await page.evaluate("document.activeElement.dataset.call") == 'worker-1'
    await page.evaluate("activity.finish('stopped')")


@pytest.mark.asyncio
async def test_provider_route_attaches_to_its_invocation_during_review(page):
    await page.evaluate("""() => {
      activity.start();
      event('activity', {id:'worker-1',agent:'Filings Research',status:'running',elapsed_ms:0});
      event('activity', {id:'review',agent:'Answer Reviewer',status:'running',elapsed_ms:100});
      event('trace', {node:'provider_route',activity_id:'worker-1',agent:'Filings Research',
        provider:'nebius',model:'DeepSeek-V4-Flash',reason:'Comparison across fiscal years'});
      event('complete', {status:'completed'});
    }""")
    await page.locator('.agent-call').first.click()
    details = await page.locator('#agent-details').inner_text()
    assert 'nebius' in details and 'DeepSeek-V4-Flash' in details and 'Comparison across fiscal years' in details
    await page.locator('.agent-call').nth(1).click()
    assert 'DeepSeek-V4-Flash' not in await page.locator('#agent-details').inner_text()


@pytest.mark.asyncio
async def test_shared_tavily_calls_are_visible_in_each_agents_details(page):
    await page.evaluate("""() => {
      activity.start();
      for (const [id, agent] of [['risk', 'Risk Summary'], ['current', 'Current Developments']]) {
        event('activity', {id, agent, status:'running'});
        event('trace', {node:'live_mcp', agent, server:'tavily-mcp', tool:'tavily_search'});
        event('activity', {id, agent, status:'completed'});
      }
    }""")
    for call in await page.locator('.agent-call').all():
        await call.click()
        assert 'tavily-mcp · tavily_search' in await page.locator('#agent-details').inner_text()
    await page.evaluate("activity.finish('stopped')")


@pytest.mark.asyncio
async def test_profile_switch_submits_selection_and_uses_shared_model_details(page):
    requests = []
    async def chat(route):
        body = route.request.post_data_json
        requests.append(body)
        model = 'nvidia/hosted-model' if body['generation_profile'] == 'api' else 'codex-model'
        import json
        frames = [('activity', {'id': 'worker', 'agent': 'Financial Data', 'status': 'running'}),
                  ('trace', {'node': 'provider_route', 'activity_id': 'worker', 'provider': body['generation_profile'], 'model': model, 'reason': 'Selected models'}),
                  ('activity', {'id': 'worker', 'agent': 'Financial Data', 'status': 'completed'}),
                  ('complete', {'status': 'completed'})]
        await route.fulfill(content_type='text/event-stream', body=''.join(
            'event: ' + kind + '\ndata: ' + json.dumps(data) + '\n\n' for kind, data in frames))
    await page.route('**/api/chat', chat)
    await page.wait_for_function("!document.getElementById('generation-profile').disabled")
    await page.locator('#question').fill('Show reported revenue')
    for profile, model in [('codex', 'codex-model'), ('api', 'nvidia/hosted-model')]:
        await page.locator('#generation-profile').select_option(profile)
        await page.locator('#ask').click()
        await page.wait_for_function("!document.getElementById('ask').disabled")
        await page.locator('.agent-call').click()
        assert model in await page.locator('#agent-details').inner_text()
    assert [body['generation_profile'] for body in requests] == ['codex', 'api']


@pytest.mark.asyncio
@pytest.mark.parametrize('status', ['stopped', 'failed', 'unverified'])
async def test_interrupted_activity_freezes_and_next_request_resets(page, status):
    await page.evaluate("""status => {
      activity.start();
      event('activity', {id:'worker-1',agent:'Financial Data',status:'running',elapsed_ms:0});
      activity.finish(status);
    }""", status)
    assert await page.locator('#agent-activity li').get_attribute('data-status') == status
    frozen = await page.locator('.agent-duration').inner_text()
    await page.wait_for_timeout(350)
    assert await page.locator('.agent-duration').inner_text() == frozen
    await page.evaluate('activity.start()')
    assert not await page.locator('.agent-call').count()
    assert await page.locator('#agent-activity').inner_text() == 'Waiting'
    assert await page.locator('#agent-details').is_hidden()
    await page.evaluate("activity.finish('stopped')")


@pytest.mark.asyncio
async def test_activity_layout_fits_a_phone_and_uses_labeled_distinct_colors(page):
    await page.set_viewport_size({'width': 390, 'height': 844})
    await page.emulate_media(reduced_motion='reduce')
    await page.evaluate("""() => {
      activity.start();
      Object.keys(AgentActivity.colors).forEach((agent, i) => {
        event('activity', {id:String(i),agent,status:'running',elapsed_ms:i*1000});
        event('activity', {id:String(i),agent,status:'completed',elapsed_ms:(i+1)*1000});
      });
      event('complete', {status:'completed'});
    }""")
    assert await page.locator('.agent-name').count() == 5
    colors = await page.locator('.agent-name').evaluate_all('nodes => nodes.map(e => getComputedStyle(e).color)')
    assert len(set(colors)) == 5
    await page.locator('#timeline summary').click()
    assert await page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert await page.locator('#activity-panel').evaluate('e => e.getBoundingClientRect().top') < await page.locator('.answer-panel').evaluate('e => e.getBoundingClientRect().top')


@pytest.mark.asyncio
async def test_cards_show_provider_model_and_routing_summary_with_reroute_reason(page):
    await page.evaluate("""() => {
      activity.start();
      event('activity', {id:'plan',agent:'Request Planner',status:'running',elapsed_ms:0});
      event('trace', {node:'provider_route',activity_id:'plan',agent:'Request Planner',provider:'nebius',model:'DeepSeek-V4-Flash',rule:'structured_plan',reason:'Capability'});
      event('activity', {id:'w1',agent:'Filings Research',status:'running',elapsed_ms:10});
      event('trace', {node:'provider_route',activity_id:'w1',agent:'Filings Research',provider:'nvidia',model:'nemotron',rule:'grounded_synthesis',reason:'Cost'});
      event('trace', {node:'provider_route',activity_id:'w1',agent:'Filings Research',provider:'nvidia',model:'nemotron',rule:'grounded_synthesis',reason:'Cost'});
      event('activity', {id:'review',agent:'Answer Reviewer',status:'running',elapsed_ms:20});
      event('trace', {node:'provider_route',activity_id:'review',agent:'Answer Reviewer',provider:'gemini',model:'gemini-3.8-flash',rule:'independent_review',reason:'Small'});
    }""")
    assert await page.locator('.agent-call .agent-model').all_text_contents() == ['nebius · DeepSeek-V4-Flash', 'nvidia · nemotron', 'gemini · gemini-3.8-flash']
    assert await page.locator('#routing-summary').inner_text() == 'Planner Nebius (capability) · Research NVIDIA (cost) · Review Gemini (independent check, small input)'
    await page.evaluate("""event('trace', {node:'provider_fallback',activity_id:'review',agent:'Answer Reviewer',blocked_provider:'gemini',provider:'nebius',model:'DeepSeek-V4-Flash',reason:'Gemini review failed (HTTP 429); Nebius reviews'})""")
    assert (await page.locator('#routing-summary').inner_text()).endswith('Review Nebius (rerouted: Gemini review failed (HTTP 429); Nebius reviews)')
    await page.evaluate("activity.finish('stopped')")


@pytest.mark.asyncio
async def test_rejected_request_shows_the_server_reason(page):
    async def reject(route):
        await route.fulfill(status=422, content_type='application/json', body='{"detail":[{"msg":"String should have at least 3 characters"}]}')
    await page.route('**/api/chat', reject)
    await page.locator('#question').fill('abc')
    await page.locator('#ask').click()
    await page.wait_for_function("!document.getElementById('ask').disabled")
    assert await page.locator('#status').inner_text() == 'Request rejected: 422 — String should have at least 3 characters'


@pytest.mark.asyncio
async def test_clean_eof_without_complete_retains_text_and_freezes_activity(page):
    import json
    frames = [("activity", {"id": "worker", "agent": "Filings Research", "status": "running"}), ("token", "Partial streamed evidence.")]
    async def truncated(route):
        await route.fulfill(content_type="text/event-stream", body="".join(f"event: {kind}\ndata: {json.dumps(data)}\n\n" for kind, data in frames))
    await page.route("**/api/chat", truncated)
    await page.locator("#question").fill("Explain AMD FY2025 strategy")
    await page.locator("#ask").click()
    await page.wait_for_function("!document.getElementById('ask').disabled")
    assert "Interrupted stream" in await page.locator("#status").inner_text()
    assert "Partial streamed evidence" in await page.locator("#answer").inner_text()
    assert await page.locator("#agent-activity li").get_attribute("data-status") == "unverified"
    assert await page.locator("#stop").is_disabled()


@pytest.mark.asyncio
async def test_browser_question_alone_sets_each_agent_request_scope(page, monkeypatch, tmp_path):
    import asyncio
    from types import SimpleNamespace
    import httpx
    import main
    monkeypatch.setattr(main.app.state, "turns", asyncio.Semaphore(2), raising=False)
    monkeypatch.setattr(main.app.state, "index", SimpleNamespace(coverage=lambda: {
        "NVDA": [2024, 2025, 2026], "AMD": [2024, 2025], "INTC": [2024, 2025], "QCOM": [2024, 2025]}), raising=False)
    monkeypatch.setattr(main.app.state, "financials", SimpleNamespace(path=tmp_path / "absent"), raising=False)
    requests, scopes = [], []
    async def worker(index, question, companies, years, **kwargs):
        scopes.append((companies, years))
        yield {"type": "trace", "data": {"node": "task_selection", "companies": companies, "years": years,
            "decision": "Filings Research", "task": {"plan": [{"worker": "research"}]}}}
        yield {"type": "answer", "data": "Request scope reaches the worker."}
        yield {"type": "complete", "data": {"status": "completed"}}
    monkeypatch.setattr(main, "events", worker)
    async def chat(route):
        requests.append(route.request.post_data_json)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url="http://fixture") as client:
            response = await client.post("/api/chat", json=requests[-1])
        await route.fulfill(status=response.status_code, content_type="text/event-stream", body=response.text)
    await page.route("**/api/chat", chat)
    for preset, question, companies, years in (
        ("Company research brief", "Show Qualcomm FY2025 annual revenue", ["QCOM"], [2025]),
        ("Full company review", "Compare NVIDIA and Intel FY2024 annual risks", ["NVDA", "INTC"], [2024]),
        ("Compare risk changes", "Explain AMD FY2025 Q1 acquisition disclosure", ["AMD"], [2025]),
    ):
        await page.get_by_role("button", name=preset, exact=True).click()
        await page.locator("#question").fill(question)
        await page.locator("#ask").click()
        await page.wait_for_function("!document.getElementById('ask').disabled")
        assert scopes[-1] == (companies, years)
        assert requests[-1]["question"] == question
        assert "companies" not in requests[-1] and "years" not in requests[-1]
        label = await page.locator("#interpreted-scope").inner_text()
        assert all(company in label for company in companies) and f"FY{years[0]}" in label
    assert not await page.locator('input[type="checkbox"], #company, #year').count()


@pytest.mark.asyncio
async def test_web_only_scope_does_not_display_a_fiscal_filter(page):
    await page.evaluate("""() => {
      event('trace', {node:'request_understanding',plan:{outputs:[{id:'R1',kind:'current_developments',description:'Apple update',companies:['Apple'],external:true}]}});
      event('trace', {node:'task_selection',companies:['AMD'],years:[2025],decision:'Current Developments',task:{plan:[{worker:'web'}]}});
    }""")
    label = await page.locator('#interpreted-scope').inner_text()
    assert 'no filing-year filter' in label and 'FY2025' not in label


@pytest.mark.asyncio
async def test_quant_table_primary_single_result_compact_and_phone_readable(page):
    from src.analysis_artifacts import chart_data, render_chart
    from tests.test_quant_charts import row
    rows = [row(), row("C2", basis="ytd", value="2950000000"), row("C3", fiscal_year=2024, value="-1000000000")]
    png = render_chart(chart_data(rows))
    await page.route("**/fixture-chart.png", lambda route: route.fulfill(content_type="image/png", body=png))
    data = {"calculations": [{**r, "display_value": r["value"], "inspection_url": "/api/analysis/fixture/calculations/" + r["source_id"], "start": "2024-12-29", "end": "2025-06-28"} for r in rows], "downloads": [{"name": "PNG chart", "url": "/fixture-chart.png"}]}
    await page.evaluate("data => displayArtifacts(data)", {**data, "calculations": data["calculations"][:1]})
    assert not await page.locator("#artifacts details").get_attribute("open")
    assert (await page.locator("#artifacts table a").inner_text()).strip() == "[C1]"
    assert "quarter only" in await page.locator("#artifacts table").inner_text()
    await page.evaluate("data => displayArtifacts(data)", data)
    await page.set_viewport_size({"width": 390, "height": 844})
    await page.locator("#artifacts summary").click()
    assert "YTD" in await page.locator("#artifacts table").inner_text()
    assert "FY2024" in await page.locator("#artifacts table").inner_text()
    assert await page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert await page.locator(".quant-chart").evaluate("e => e.scrollWidth > e.clientWidth")
