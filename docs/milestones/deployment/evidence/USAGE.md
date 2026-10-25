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

Public-URL probes are complete against the first Cloud Run revision. Both image tags are pushed. Cloud infrastructure cost is not yet measured. The initial budget CLI failures are resolved through stable REST APIs: [budget evidence](BUDGET.json) records the verified $10 monthly project budget and email channel. The preserved [initial attempt](INITIAL_ATTEMPT.md) is superseded by the [final report](FINAL_REPORT.md).

## Measured milestone totals (2026-10-24 Pacific)

| Batch | Nebius USD | Gemini USD | NVIDIA USD | Tavily estimated credits |
| --- | ---: | ---: | ---: | ---: |
| Local clean image | $0.01867460 | $0.00761550 | $0 | 0 |
| Public frozen probes | $0.61834052 | $0.15294000 | $0 | 80 |
| Chrome completed answer | $0.00412692 | $0.00457800 | $0 | 0 |
| Forced activation diagnostic | $0.01962660 | $0.01304250 | $0 | 0 |
| Four simultaneous requests | $0.01757910 | $0.01639800 | $0 | 0 |
| Shared live MCP and links | $0.02158548 | $0.00962325 | $0 | 10 |
| Deployed RAGAS development | $0.01781052 | $0 | $0 | 0 |
| Deployed RAGAS held-out | $0.00373198 | $0 | $0 | 0 |
| Final idle cold and warm | $0.01853152 | $0.01429500 | $0 | 0 |
| Final Quant and links | $0.00374640 | $0.00282675 | $0 | 0 |

Known token estimates: Nebius **$0.74375364**, Gemini **$0.22131900**, NVIDIA **$0**; Tavily **90 estimated credits**. One canceled Chrome request lacks final usage and is not assumed free. Earlier approximately $1.77 Gemini usage remains outside these milestone totals. No runtime spend block is added.

Cloud Run observations cover 2831.180 billable instance-seconds; baseline gross compute estimate **$0.082104** before free tier and credits. Request/network/registry/secret costs and extra startup CPU boost are excluded, so this is not an invoice. Cloud memory's highest observed sample is 1087.1 MiB. Dashboards remain authoritative; account-level usage may include other work.

## UI-first startup follow-up — 2026-10-25 UTC

Pre-batch estimate: Nebius **$0.30**, Gemini **$0.15**, NVIDIA **$0**, Tavily **10 credits** for bounded local/public filing, browser, comparison, concurrency and live-path checks. Cold/warm page and initialization measurements make no provider calls. Offline tests and retrieval-equivalence checks also make no provider calls. This estimate leaves the original milestone caps unchanged; measured follow-up usage is recorded separately below after capture.

| Follow-up batch | Nebius USD | Gemini USD | NVIDIA USD | Tavily estimated credits |
| --- | ---: | ---: | ---: | ---: |
| Local filing and greeting | $0.01074920 | $0.00373950 | $0 | 0 |
| Eight public regression requests | $0.02330174 | $0.03373800 | $0 | 6 |
| Chrome completed filing answer | $0.00411236 | $0.00288450 | $0 | 0 |
| Question during idle-cold initialization | $0.00482412 | $0.00258750 | $0 | 0 |
| Three matched warm questions | $0.01369690 | $0.01292250 | $0 | 0 |

The browser Stop check cancels one additional request before final usage capture; its spend is unobserved and is not assumed free. Tavily uses the existing conservative ledger basis of two estimated credits per uncached call (two searches and one extraction). These are token/trace estimates, not account invoices.

Remaining batch estimate before execution: the question during natural-idle initialization plus three matched warm questions should use at most **$0.05 Nebius**, **$0.03 Gemini**, **$0 NVIDIA**, **0 Tavily credits**. This is within the overall follow-up estimate above. The page/initialization portion itself makes no provider calls.

Completed follow-up known estimates: Nebius **$0.05668432**, Gemini **$0.05587200**, NVIDIA **$0**, Tavily **6 estimated credits**, plus the unobserved canceled-request usage. Cumulative known M14 plus follow-up estimates are Nebius **$0.80043796**, Gemini **$0.27719100**, NVIDIA **$0**, Tavily **96 estimated credits**. Earlier approximately $1.77 Gemini usage remains outside these milestone totals. No additional model judging was run; [startup evidence](STARTUP_MEASUREMENTS.json) records the capture basis. Cloud Run/storage/secret charges are separate and are not inferred from model traces.
