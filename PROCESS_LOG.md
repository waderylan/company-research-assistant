# Assignment 2 Process Log

Rylan Wade, CSCI 599 Assignment 2

## AI tools used

I used Codex (gpt-6.1-sol) and Claude Code (Opus and Sonnet 5.5) for development and independent review. Codex did most of the milestone implementation and deployment. I mainly used Claude Code to test prompts by simulating users: a Sonnet subagent asked the app new questions through the browser and reported what broke. I also gave Claude Code one large correctness milestone after Codex went past the scope I asked for. I found Claude Code stayed in scope better, so I used it when I wanted a narrow, controlled change. Separate agents generated test questions without seeing the implementation's answers. The app itself runs on three providers: DeepSeek V4 Flash on Nebius, NVIDIA Nemotron Super and Gemini 3.8 Flash.

## Development narrative

I started with a simple idea: use RAG to research over company filings. I then wanted the system to act like a junior investment analyst, so I added specialist agents for financial data, calculations and risk summaries. I also added a Buy-Side Analyst for stock prices and valuation. It was interesting, but it was too much scope for this assignment, and the market data had unresolved public-display rights. I replaced it with Current Developments, which covers recent news. I chose Nebius because I received $100 in free credits at its networking event during LA Tech Week. Those credits let me explore different models, including DeepSeek V4 Flash.

The UI originally had selectors where the user picked the company and fiscal years before asking a question. While testing, I asked a Qualcomm question with AMD still selected, and the app rejected it as out of scope. A grader could easily make the same mistake. For the submission, I removed the selectors and had the app infer the company and fiscal years from each question.

**Loop: DeepSeek returns null**

DeepSeek sometimes returned `null` for tool calls in stream updates that contained no call. Our parser expected a list and crashed. This was one of seven DeepSeek bugs, and it only showed up in about 1 of every 3-6 full runs, so small test calls passed.

- **Prompt:** "A model returning null must not crash the project. Fix it in shared code instead of patching each agent."
- **Generated:** one shared module that both model connections use. It treats null as an empty list and sends malformed tool arguments back to the model so it can correct them.
- **Verified:** I added tests and confirmed they fail without the fix. I also sent a malformed tool call to the provider: it returned an error (HTTP 400) before the fix and worked (HTTP 200) after. The full test suite passed.

## Verification narrative

I tested full requests through the application and checked the deployed Cloud Run service. RAGAS faithfulness scored 1 on all four test questions, but independent agents comparing the answers with the filings still found two unsupported interpretations. I kept those errors in the evaluation report because the scores did not prove the answers were correct. I also ran against real provider keys instead of mostly saved responses, because the real runs exposed failures the saved ones hid.

**Loop: blind test questions**

- **Prompt:** "Have an isolated agent write at least 40 new questions from the view of a portfolio manager, an equity researcher and an individual investor. Include the evidence each answer needs and what counts as a failure. It must not see the implementation. Then run them on the real app."
- **Generated:** the agent worked in a separate copy of the repo with only the product brief and wrote 48 questions, which were locked before I ran any. After fixes, a second agent wrote 24 new ones. The fixes covered company and year scope, fiscal periods, the AMD amendment and conflicting inputs.
- **Verified:** I worked with another agent over several rounds to find out what was wrong in each failure and how to fix it. The first round gave 44 passes and 4 cases I could not verify. The second round started at 14 passes and 9 failures and ended at 24 of 24 after fixes. I also checked 606 source links and replayed 209 calculations separately from the app.

## What you learned

The main thing I learned is that AI agents keep adding scope, and that choosing what not to build is a core part of modern engineering. The agents never told me a feature was unnecessary. During one grader-readiness pass, the agent added things I did not ask for, including a grounding reviewer, a scope banner and extra model rows in the UI. I also cut the Buy-Side Analyst and the company and year selectors, because neither was worth the complexity for this assignment. Each addition made sense on its own, so the only way to catch the problem was to ask whether the extra work made the answers better. I also learned to pick the tool by the job: Claude Code for narrow changes and simulated users, Codex for broad implementation.

The grounding reviewer is a good example. It was a second reviewer, added on top of the one that already checks the final answer, and it checked each claim against its source passage. The AI said it would improve reliability, but it was a waste of effort and made answers worse by removing valid ones. I had it removed while retaining citation and arithmetic checks. Independent reviews helped identify problems, but I still had to decide which changes to keep based on source support and whether the original request was answered.
