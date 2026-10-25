# M14 usage ledger

Date: 2026-10-24 (America/Los_Angeles). Release source: `caa841bac918d380796e7c5fbc2d6542eaa4f3fb`. Estimates use provider-reported tokens and configured prices; provider dashboards remain authoritative. Earlier milestone spend is separate.

Milestone ceilings: Nebius $80, Gemini $1.00 additional, Tavily 2,000 project credits including earlier use. NVIDIA developer access has no token charge and allows 40 requests/minute. The earlier Gemini approximately $1.77 remains recorded in M15.

| Batch | Basis | Nebius USD | Gemini USD | NVIDIA USD | Tavily credits | Scope |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Local clean-image acceptance | estimate before execution | 0.03 | 0.02 | 0 | 0 | One filing question and one bare greeting; no web request |
| Local clean-image acceptance | measured token estimate | 0.01867460 | 0.00761550 | 0 | 0 | G01 bare and G05 bare; $0.02629010 total; see [capture](LOCAL_ACCEPTANCE.json) |
| Public frozen probes | estimate before execution | 1.50 | 0.30 | 0 | 150 | Full frozen scoped/bare set; test runner guards at $0.60 Gemini and 200 Tavily credits; no application spend block |
| Deployed static RAGAS | estimate before execution | 0.05 | 0 | 0 | 0 | Eight development plus four held-out questions; unchanged static Research worker, no reviewer or web; local subscription judge |
| Public UI, concurrency, cold/warm checks | estimate before execution | 0.30 | 0.10 | 0 | 10 | Targeted requests after frozen capture; measure actual traces and ledgers |

Google Cloud billing is linked to `csci-599-hw2` (read-only preflight). Cloud Run, registry and build charges are separate from model estimates. No budget guard changes the hosted application's availability.

Public-URL probes are running against the first Cloud Run revision. Both image tags are pushed. Cloud infrastructure cost is not yet measured. The initial budget CLI failures are resolved through stable REST APIs: [budget evidence](BUDGET.json) records the verified $10 monthly project budget and email channel. The initial partial [report](FINAL_REPORT.md) remains pending final verification.
