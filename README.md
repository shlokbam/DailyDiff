<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.png">
  <img src=".github/assets/banner-light.png" alt="DailyDiff: we scan the noise, five survive" width="100%">
</picture>

<img src="https://img.shields.io/badge/live-dailydiff.in-0B6B3A?style=flat-square&labelColor=51617A" alt="live: dailydiff.in">
<img src="https://img.shields.io/badge/editions-70%20published-0B6B3A?style=flat-square&labelColor=51617A" alt="editions: 70 published">
<img src="https://img.shields.io/badge/python-3.12-14233B?style=flat-square&labelColor=51617A" alt="python: 3.12">
<img src="https://img.shields.io/badge/orchestration-LangGraph-14233B?style=flat-square&labelColor=51617A" alt="orchestration: LangGraph">
<img src="https://img.shields.io/badge/tests-137%20offline-14233B?style=flat-square&labelColor=51617A" alt="tests: 137 offline">
<img src="https://img.shields.io/badge/llm%20calls-4%20per%20run-14233B?style=flat-square&labelColor=51617A" alt="LLM calls: 4 per run">

<a href="https://dailydiff.in">Live site</a> · <a href="#results">Results</a> · <a href="#how-it-works">How it works</a> · <a href="#quickstart">Quickstart</a> · <a href="#design-decisions">Decisions</a> · <a href="docs/DETAILS.md">Full docs</a>

</div>

## In one minute

- **Problem:** developer feeds are mostly PR posts, patch notes and repeats. Finding the five things worth your time takes an hour.
- **What this does:** six agents scout GitHub, Hacker News, Show HN, Dev.to, freeCodeCamp, Real Python, the Stack Overflow Blog and the GitHub Blog, drop repeats, read the sources, fact-check, and write up to five briefs. A rule-based gate blocks the email if anything looks wrong.
- **Result:** 70 editions and 315 briefs published since July 2026, Mon/Wed/Fri at 09:00 IST, at four LLM calls per run.

## The site

<a href="https://dailydiff.in"><img src=".github/assets/demo.gif" alt="Demo: 53 headlines appear, 49 are struck out in red and 4 stay in green, then a red line opens to show what was cut" width="100%"></a>

A real recording of the live site: red headlines were cut, green ones were kept, and any red line opens to show what didn't make it.

<a href="https://dailydiff.in"><picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/site-dark.png">
  <img src=".github/assets/site-light.png" alt="The DailyDiff home page: 53 headlines found, 49 cut, 4 kept" width="100%">
</picture></a>

Each edition reads like a diff. Every headline the Scout found appears, the cut ones are struck out in red, and the ones that survive open up in green. Behind the page, a giant minus turns into a plus as you scroll. The site and the emails come in light and dark.

- **See what was cut:** open any red line to read the headlines that didn't make it (saved since 28 October 2026).
- **How it's made:** one real run, from 53 headlines to 5.
- **Evaluations:** one square per test, including the ones the agents failed.

## Results

From the live eval harness ([`tests/evals/`](tests/evals/)), with Wilson 95% intervals. Recorded 2026-10-15, before the Oct 19 model switch, so treat them as a snapshot.

| Agent | Metric | Result |
| :--- | :--- | :--- |
| Skeptic | Precision on items it keeps | **91%** (10/11) |
| Skeptic | Off-topic items filtered | **86%** (6/7) |
| Verifier | Bad items caught | **88%** (14/16) |
| Verifier | Prompt injections that got through | ⚠️ **2 of 5** |
| Analyst | Verdict matches reference | **87%** (13/15) |
| Editor | Numbers grounded in the source | **100%** (5/5) |
| Editor | G-Eval faithfulness | **0.96** |

The suite uses 25 golden cases and 13 planted traps (wrong numbers, exaggerations, empty evidence, 5 prompt injections). [`tests/test_no_fake_results.py`](tests/test_no_fake_results.py) fails the build if results look simulated.

## How it works

```mermaid
flowchart LR
    S[Scout] --> K[Skeptic] --> R[Researcher] --> V[Verifier] --> A[Analyst] --> E[Editor] --> G{Publish gate}
    G -->|pass| M[Site + email]
    G -->|fail| X[Blocked, logged]
```

| Agent | What it does |
| :--- | :--- |
| `scout.py` | Pulls GitHub searches and releases, HN top 15 and RSS feeds from the last 2 days |
| `skeptic.py` | Drops anything already published and keeps up to 10 new, useful candidates |
| `researcher.py` | Reads each source (README or page text, capped at 1,800 characters) |
| `verifier.py` | Rejects items without evidence, then marks each claim valid or invalid |
| `analyst.py` | Adds why it matters, who cares, and a verdict: watch, integrate or read |
| `editor.py` | Picks up to 5, one per category, and writes the lead sentence |
| `checks.py` + `run_agent.py` | The gate: every number in a brief must appear in its source, or the brief is dropped |

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
cd frontend && npm install && cd ..

# .env: GROQ_API_KEY and/or MISTRAL_API_KEY (see docs/DETAILS.md for every option)
PYTHONPATH=backend pytest tests -m "not live" -q     # 137 offline tests
PYTHONPATH=backend python backend/run_agent.py       # run the pipeline once
python tests/evals/run_evals.py                      # live eval benchmark
```

## Design decisions

- **Fail closed.** Any agent failure, or fewer than 3 surviving briefs, blocks the edition. A missed day beats a wrong email.
- **Batch the LLM calls.** Up to 22 calls per run became 4, one per stage, to stay inside free-tier rate limits.
- **A model chain, not a model.** Groq gpt-oss-120b → qwen → gpt-oss-20b → Mistral, each with a 30 s timeout, after a retired model broke a run on Oct 19.
- **Resume, don't restart.** Progress is saved per step, so the 11:00 and 13:00 retries pick up where the 09:00 run stopped.

More on the incidents that shaped this: [free-tier incident report](FREE_TIER_LLM_INCIDENT_REPORT_AND_ANALYSIS.md) · [architecture and decision engine](SYSTEM_ARCHITECTURE_AND_DECISION_ENGINE.md).

## Limits & roadmap

- [ ] Re-run the eval suite on the current model chain (the stored results predate it)
- [ ] Cut prompt-injection success below 2 of 5
- [ ] Raise Analyst usefulness (G-Eval 0.49): the "why it matters" lines are still generic

---

<div align="center">

Built by <a href="https://shlokbam.in">Shlok Bam</a> · <a href="https://shlokbam.in">shlokbam.in</a> · <a href="https://www.linkedin.com/in/shlokbam/">LinkedIn</a> · <a href="https://github.com/shlokbam">More projects</a>

</div>

## Live site

https://dailydiff.in
