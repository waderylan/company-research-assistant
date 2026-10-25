# Deployed static RAGAS — 2026-10-24 Pacific

**Measured public Cloud Run**, UTC capture date 2026-10-25; product commit `caa841bac918d380796e7c5fbc2d6542eaa4f3fb`, generation revision `csci599-a2-00002-9fz`. URL: `[REDACTED]`; local URL remains in ignored `.cloud-run-url`.

Generation invokes the unchanged static Research worker through the public service, with web search disabled. It supplies only question, company and year. No reference answer or expected facts reach generation. Source hashes and corpus fingerprint match local evaluation inputs before and after capture. This measures filing RAG, not the supervisor, answer reviewer or Tavily. Both cohorts record zero Tavily credit delta.

The same pinned RAGAS 0.4.3 algorithms, `gpt-6.1-sol` local Codex judge, ONNX embeddings, datasets and held-out reference erratum are used. Original held-out questions are now public regression questions. All 12 captures complete and all 48 metric values are present. Two Windows `taskkill` cleanup timeouts made context precision unavailable temporarily; only those missing metrics were retried against identical captures and caches with one judge call at a time. All available numeric scores were preserved. Initial attempts and retry history remain in the [new JSON report](../../../evaluation-deployed-ragas.json). [Arithmetic replay](RAGAS_VERIFY_DEPLOYED.json) verifies 48 values with zero model calls.

| Cohort | n | Faithfulness | Answer relevance | Context precision | Context recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| deployed_development | 8 | 0.9693 | 0.7778 | 0.6881 | 0.9583 |
| deployed_heldout | 4 | 0.9500 | 0.8043 | 0.8553 | 0.7000 |

## Earlier local-hosted comparison

| Run | n | Faithfulness | Answer relevance | Context precision | Context recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Local hosted held-out, 2026-10-22 | 4 | 1.0000 | 0.8353 | 0.8025 | 1.0000 |
| Local hosted held-out, m11-v3, 2026-10-24 | 4 | 0.9038 | 0.7508 | 0.8439 | 0.9500 |
| deployed_heldout | 4 | 0.9500 | 0.8043 | 0.8553 | 0.7000 |

The earlier development refined cohort uses local Codex generation (0.9821 / 0.7969 / 0.7430 / 1.0000); no earlier hosted development cohort exists. Its different serving profile prevents a direct deployment comparison. New held-out recall is 0.7000: the Intel 14A case scores 0 and the customer-definition case 0.8. These valid values were not rerun or replaced. With n=4 and one new answer per question, differences do not identify a deployment effect. No independent human/source audit was repeated; the judge can miss factual errors.

## Serving latency and cost

| Cohort | Retrieval median s | Model wait median s | Worker answer TTFT median s | Total median s | Generation token estimate |
| --- | ---: | ---: | ---: | ---: | ---: |
| deployed_development | 0.954 | 7.495 | 7.136 | 8.837 | $0.01781052 |
| deployed_heldout | 0.889 | 3.928 | 3.250 | 4.614 | $0.00373198 |

Total hosted generation is **$0.02154250** for 12 requests ($0.00179521 each): Nebius token estimates; NVIDIA developer calls cost $0; Gemini and Tavily are unused. Provider-ledger deltas total $0.021534 after per-call microdollar truncation, consistent with the usage traces. The judge uses the existing local subscription, with no provider-key judge or embedding calls; subscription fees and unexposed tokens are excluded. Timing here is worker-side; public SSE cold/warm latency is reported in [evaluation](../../../evaluation.md#cloud-run-deployment-2026-10-24).
