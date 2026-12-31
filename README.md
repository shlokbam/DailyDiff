<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.png">
  <img src=".github/assets/banner-light.png" alt="DailyDiff: we scan the noise, five survive" width="100%">
</picture>

<img src="https://img.shields.io/badge/live-dailydiff.in-0B6B3A?style=flat-square&labelColor=51617A" alt="live: dailydiff.in">
<img src="https://img.shields.io/badge/editions-73%20published-0B6B3A?style=flat-square&labelColor=51617A" alt="editions: 73 published">
<img src="https://img.shields.io/badge/agents-4%20on%20LangGraph-14233B?style=flat-square&labelColor=51617A" alt="agents: 4 on LangGraph">
<img src="https://img.shields.io/badge/checker%20recall-94%25%20easy%2C%2084%25%20hard-14233B?style=flat-square&labelColor=51617A" alt="Checker recall: 94% easy, 84% hard">
<img src="https://img.shields.io/badge/tests-271%20offline-14233B?style=flat-square&labelColor=51617A" alt="tests: 271 offline">
<img src="https://img.shields.io/badge/python-3.12-14233B?style=flat-square&labelColor=51617A" alt="python: 3.12">

<a href="https://dailydiff.in">Live site</a> · <a href="#how-the-agents-work-together">How it works</a> · <a href="#results">Results</a> · <a href="#when-something-breaks">When something breaks</a> · <a href="#quickstart">Quickstart</a>

</div>

## In one minute

- **Problem:** developer feeds are full of promotion, patch notes and repeats. Finding the few things worth your time takes an hour.
- **What this does:** a team of four AI agents picks, writes and fact-checks up to five developer stories, every Monday, Wednesday and Friday at 9:00 IST. No person is in between.
- **What makes it different:** every sentence must come with an exact quote from its article. One agent writes, another checks, and a third decides what gets fixed, replaced or dropped.
- **Result:** 73 editions and 328 stories since July 2026. The agent team has made them since 28 December 2026; a fixed pipeline made the earlier ones.

<a href="https://dailydiff.in"><img src=".github/assets/demo.gif" alt="Demo: 53 headlines appear, 49 are struck out in red and 4 stay in green, then a red line opens to show what was cut" width="100%"></a>

Each edition reads like a diff. Red headlines were cut, green ones were kept, and any red line opens to show what didn't make it.

## How the agents work together

```mermaid
flowchart LR
    C[Collector] --> F[Filter] --> K[Checker<br/>opens each page]
    K --> B{Boss}
    B -->|too few good stories| K
    B -->|picks up to 5| W[Writer] --> R[Checker<br/>every sentence]
    R --> B2{Boss}
    B2 -->|rewrite, or use a spare| W
    B2 -->|all proven| G{Gate} --> P[Site and email]
```

| Who | What it does | Uses AI |
| :--- | :--- | :--- |
| **Collector** | Finds 50 to 80 headlines from 8 sources | No |
| **Filter** | Scores them and passes on the best 10, at most 3 from one source | Yes |
| **Checker** | Opens each article and accepts or rejects it. To reject, it must show proof | Yes |
| **Boss** | Picks up to 5. Later it sends weak stories back, brings in a spare, or drops them | Yes, when there is a choice |
| **Writer** | Writes from the article itself, with an exact quote for every sentence | Yes |
| **Checker, again** | Compares every sentence with the article, and changes only the wrong words | Yes |
| **Gate** | Last check by plain code: links, numbers and missing fields. No agent can skip it | No |

The agents never talk to each other directly. They share one notebook (the LangGraph state): each agent reads the notes about a story, does its job and adds its own. The Collector and the Filter always run in the same order. From the Boss onwards, the path depends on what the agents find.

**See a real run:** [How it's made](https://dailydiff.in/#/how-its-made) follows the latest edition, story by story, with every agent's notes.

## Results

**Can the Checker spot a wrong sentence?** It never saw the answers. Each test ran 3 times, and it made the same decision on every sentence each time.

| Test | Recall: mistakes it caught | Precision: flags that were right |
| :--- | :--- | :--- |
| Easy: 100 sentences, with mistakes we planted | **94%** (47 of 50) | **100%** (47 of 47) |
| Hard: 50 sentences, 19 of them from our own Writer | **84%** (21 of 25) | **84%** (21 of 25) |

**What to know about these numbers**

- An AI assistant wrote the answer key, and a second model checked it. It isn't human-labelled.
- The tests are small. With 25 wrong sentences, one miss moves the hard recall by 4 points.
- Half of the sentences are wrong on purpose. Real editions have far fewer mistakes.

**The first two team editions**

| Edition | Headlines found | Published | AI calls | Whole job |
| :--- | :--- | :--- | :--- | :--- |
| 28 December 2026 | 64 | 4 | 13 | 7 minutes |
| 30 December 2026 | 77 | 4 | 21 | 8 minutes |

Faithfulness before and after the Checker, task success, and cost per edition are next. [Evaluations](https://dailydiff.in/#/evaluations) shows every tested sentence, including the ones the Checker got wrong.

<details>
<summary>Older results, from the fixed pipeline (October 2026)</summary>

These tests are for the earlier pipeline, not the agent team. From the live eval harness ([`tests/evals/`](tests/evals/)), with Wilson 95% intervals. Recorded 2026-10-15, before the Oct 19 model switch, so treat them as a snapshot.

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

</details>

## When something breaks

| Problem | What happens |
| :--- | :--- |
| A model is down or over its limit | The next one answers: gpt-oss-120b, qwen3.8-27b, gpt-oss-20b, then ministral-14b if a Mistral key is set |
| The free limit per minute is close | The team counts its own tokens and waits before it asks |
| AI calls or time run out | Finished stories are kept, and the 11:00 and 13:00 runs continue from the notebook |
| Fewer than 3 good stories | Nothing is sent. A missed day beats a wrong email |
| The agent team crashes | The earlier fixed pipeline finishes the edition |

## Design decisions

- **The Writer reads the article, not another agent's notes.** Notes lost conditions and swapped comparisons, and the mistakes ended up in the text.
- **The Checker corrects instead of grading.** Asked only to judge, it caught 1 to 4 of 7 known mistakes. Asked to correct, it fixed or removed all 7.
- **Code checks what code can check.** Quotes, numbers and links are matched by plain code, so a model can't talk its way past them.
- **Free models only.** One edition fits inside Groq's free limits, at about 20 AI calls.

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt pytest
cd frontend && npm install && cd ..

# .env: GROQ_API_KEY and/or MISTRAL_API_KEY (docs/DETAILS.md lists every option)
PYTHONPATH=backend pytest tests -m "not live" -q                  # 271 offline tests
AGENT_MODE=team PYTHONPATH=backend python backend/run_agent.py    # make one edition with the agent team
cd frontend && npm run dev                                        # the site
```

The agents are in [`backend/app/team/`](backend/app/team/), and the Checker tests with every saved round are in [`tests/evals/checker/`](tests/evals/checker/). The answer keys stay out of the repo because they contain long parts of other people's articles.

**Read more:** [design of the agent team](docs/superpowers/specs/2026-12-23-multi-agent-team-design.md) · [setup and options](docs/DETAILS.md) (its architecture part still describes the earlier pipeline) · [free-tier incident report](FREE_TIER_LLM_INCIDENT_REPORT_AND_ANALYSIS.md)

## Known limits

- The Checker still misses some mistakes, mostly a claim given to the wrong person, or a missing "only if".
- A story can be true and still leave out something important.
- Some days bring little real news, because many news links can't be read by our code.

---

<div align="center">

Built by <a href="https://shlokbam.in">Shlok Bam</a> · <a href="https://shlokbam.in">shlokbam.in</a> · <a href="https://www.linkedin.com/in/shlokbam/">LinkedIn</a> · <a href="https://github.com/shlokbam">More projects</a>

</div>
