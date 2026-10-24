# M15 usage ledger

Caps for this job (outside RAGAS): Gemini $1.50, Nebius $1.50, Tavily 100 credits. Costs are token estimates from provider usage; Tavily credits are the local ledger's estimate of 2 per uncached call (`artifacts/live/usage.sqlite3`, cumulative). Provider dashboards are the authoritative record.

| Date | Phase | Gemini USD | Nebius USD | Tavily credits | Notes |
| --- | --- | --- | --- | --- | --- |
| 2026-10-24 | P0 baseline (28 probes, 55 requests) | 0 | see baseline.json | 66 | NVIDIA calls cost $0 (free endpoint). Tavily cap is 100; 34 credits remain for P1-P8. |
| 2026-10-24 | P1 gate (G12) | 0 | 0.0101 | 0 | RISK_LIVE_CHECK=off |
| 2026-10-24 | P2 gates (G01-G04,G07-like,G08,G10-G13,B07-B09,B12 live) | 0 | ~0.05 | 12 (cumulative ledger 78) | web-only G08 x2, G13 x2 |
