# Assignment 2 Process Log

Rylan Wade, CSCI 599 Assignment 2

## AI tools used

I used Codex (gpt-6.1-sol) and Claude Code (Opus and Sonnet 5.5) for development and independent review. Separate agents generated test questions without seeing the implementation's answers.

## Development narrative

I started with RAG to make company filings easier to understand, then added specialists for related tasks. Stock-price and valuation work expanded the scope and had unresolved public-display rights, so I replaced the Buy-Side Analyst with Current Developments. I chose Nebius because I received $100 in free credits at its networking event during LA Tech Week. Those credits let me explore different models, including DeepSeek V4 Flash. DeepSeek sometimes returned null for tool calls in stream updates that contained no call. Our parser expected a list and crashed. I asked for shared handling that treated null as an empty list and returned malformed tool arguments to the model for correction, so each specialist would not need its own fix.

Warm requests were still slow because the system repeated retrieval work and made extra model calls before answering. I asked Codex to cache scoped retrieval results, batch source inspections and combine completion reporting with answer generation on Nebius while keeping the agents, provider routing and verification checks. In three warm repeats of the AMD amendment question on Cloud Run, median time to the first answer token fell from 23.9 to 12.4 seconds and total response time from 28.1 to 15.9 seconds.

For the submission, I wanted the company and fiscal years inferred from each question so graders could use the assistant without managing extra UI controls.

## Verification narrative

I tested full requests through the application and checked the deployed Cloud Run service. A Qualcomm automotive-revenue question reached Financial Data, which lacked that metric, although Research could find it in the filing. The fix added a bounded Research follow-up when structured data was insufficient. I also used independent agents to compare generated answers with source passages. That review found two unsupported interpretations despite RAGAS faithfulness scores of 1. Those errors stayed in the evaluation report because the scores did not establish factual accuracy.

## What you learned

An extra grounding reviewer intended to improve reliability also removed valid answers. I had it removed while retaining citation and arithmetic checks. Independent reviews helped identify problems, but I still had to decide which changes to keep based on source support and whether the original request was answered.
