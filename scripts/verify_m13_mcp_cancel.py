"""Measure cancellation delivery during a delayed synthetic MCP call; no external calls."""

import asyncio
import json
import os
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main
from src.live_mcp import LiveGateway, UsageLedger
from src.source_collection import now, write_json


async def run():
    entered, upstream_finished, upstream_cancelled = threading.Event(), threading.Event(), threading.Event()
    clocks = {}
    os.environ['REQUEST_PLANNER'] = 'rules'
    os.environ['TAVILY_API_KEY'] = 'synthetic-m13-never-transmitted'

    class Delayed(LiveGateway):
        async def _session(self, stack):
            async def call_tool(tool, args):
                clocks['upstream_entered'] = time.perf_counter(); entered.set()
                try:
                    await asyncio.sleep(2)
                    return SimpleNamespace(model_dump=lambda **kw: {'structuredContent': {'results': []}})
                except asyncio.CancelledError:
                    upstream_cancelled.set(); raise
                finally:
                    clocks['upstream_finished'] = time.perf_counter(); upstream_finished.set()
            return SimpleNamespace(call_tool=call_tool), {'server': {'name': 'synthetic-delayed-mcp'},
                'tools': [{'name': 'tavily_search', 'inputSchema': {'properties': {}}}]}

    gateway = Delayed(mode='live', path=Path('artifacts/m13/cancel-mcp/cache'),
                      ledger=UsageLedger(Path('artifacts/m13/cancel-mcp/usage.sqlite3')))

    async def fixture(prompt, tools, handler, **kwargs):
        result = handler('search_web', {'companies': ['QCOM'], 'query': 'Qualcomm evaluation cancellation probe'})
        handler('report_outcome', {'status': 'partial', 'missing': ['Synthetic no-results probe']})
        yield {'type': 'token', 'data': 'No synthetic evidence.'}

    async with main.app.router.lifespan_context(main.app):
        main.app.dependency_overrides[main.turn_services] = lambda: main.TurnServices(gateway=gateway, model_stream=fixture)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=main.app), base_url='http://cancel.test') as client:
            task = asyncio.create_task(client.post('/api/chat', json={'question': 'What has happened with Qualcomm lately?',
                                           'companies': ['QCOM'], 'years': [2025]}))
            loop = asyncio.get_running_loop()
            def cancel():
                if not entered.wait(10): return
                time.sleep(.1)
                clocks['cancel_requested'] = time.perf_counter()
                loop.call_soon_threadsafe(task.cancel)
            watcher = threading.Thread(target=cancel, daemon=True); watcher.start()
            response = None
            try:
                response = await asyncio.wait_for(task, 15)
            except asyncio.CancelledError:
                clocks['cancel_observed'] = time.perf_counter()
            watcher.join(timeout=1)
            followup = await client.post('/api/chat', json={'question': 'What can this system do?', 'companies': ['QCOM'], 'years': [2025]})
    main.app.dependency_overrides.pop(main.turn_services, None)
    report = {'checked_at': now(), 'method': 'Production POST/SSE, LiveTools.run_live and real gateway with deterministic model and two-second synthetic MCP response. External thread schedules cancellation100ms after upstream entry; no external calls.',
              'clocks': clocks, 'upstream_cancelled': upstream_cancelled.is_set(), 'upstream_finished': upstream_finished.is_set(),
              'cancel_delivery_seconds': clocks.get('cancel_observed', time.perf_counter()) - clocks['cancel_requested'] if 'cancel_requested' in clocks else None,
              'response_returned': response is not None, 'followup_status': followup.status_code,
              'followup_completes': '"status": "completed"' in followup.text, 'ledger': gateway.ledger.snapshot()}
    write_json(Path('artifacts/m13/mcp-cancellation.json'), report)
    print(json.dumps({key: report[key] for key in ('cancel_delivery_seconds', 'upstream_cancelled', 'upstream_finished', 'response_returned', 'followup_completes')}))


if __name__ == '__main__':
    asyncio.run(run())
