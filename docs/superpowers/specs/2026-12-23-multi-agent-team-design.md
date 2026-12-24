# Multi-Agent Editorial Team: Design

**Date:** 2026-12-23
**Status:** Built on `feat/multi-agent`, off by default (`AGENT_MODE=team` turns it on).

## Why

Today's agents run once each, in a fixed order. Nobody compares the finished text with the source, and nobody can send
work back. In the first trial the Writer added small claims of its own, such as "affecting hiring pipelines".

**Goals:** text that is proven sentence by sentence, stories from more sources, inside free-tier limits, never less checked than today.
**Not goals:** more topics, a website change, letting an agent past the publish gate.

## The flow

```mermaid
flowchart LR
    S[Collector] --> F[Filter] --> C[Checker: prove the stories]
    C --> B{Boss}
    B -->|too few good stories| N[Next best 10] --> C
    B -->|picks up to 5| W[Writer] --> R[Checker: prove the text]
    R --> B
    B -->|fix one story, or use a spare| W
    B -->|all proven| G{Code gate} --> P[Website and email]
    B -->|fewer than 3| X[Try again later]
```

| Name | In the code | Does | Uses AI |
| :--- | :--- | :--- | :--- |
| Collector | `scout.py` | Finds 50 to 60 headlines from fixed sources | No |
| Filter | `skeptic.py` | Scores up to 45, passes on the best 10 and the next best 10 | Yes |
| Checker | `newsroom.py` | Proves each story with exact quotes, later compares the finished text with them | Yes |
| Boss | `newsroom.py` | Picks the final 5 and decides what happens to a story with a problem | Yes, when there is a choice |
| Writer | `newsroom.py` | Writes from proven facts only. Never sees the page | Yes |
| Gate | `run_agent.py` | Final rules: links, numbers, missing fields, at least 3 stories | No |

Collector and Filter are a fixed pipeline. The Boss can send work back in two places: before writing (next best 10) and
after writing (rewrite, spare or drop).

## Rules

- **Fair sources.** In 25 saved editions, 345 stories from Product Hunt, Reddit and new releases were found and 0 kept,
  because code kept the first 10 answers. Now the Filter sees GitHub 10, Hacker News 9, Show HN 6,
  Dev.to 6, freeCodeCamp 5, Real Python 3, Stack Overflow Blog 2, GitHub Blog 2, new releases 2 (unused places are shared), and scores each story. At most 3 per source in
  each 10 and 2 in the final 5. That last limit gives way only to reach 3 stories. Today's pipeline follows this too.
- **Sources replaced (2026-12-23).** Product Hunt refuses our requests for its pages (403) and Reddit's feed returned 404, so
  nothing from them could be proven. Show HN, Real Python, the Stack Overflow Blog and the GitHub Blog take their place.
- **Proof** is a word-for-word quote that code finds in the page text, with every number in the claim.
- **Unproven text is never published.** The Boss can choose rewrite, spare or drop, but can't overrule the Checker.
- **One bad sentence doesn't cost a story.** If the rewrite still has an unproven sentence, code cuts that sentence.
  If it is in the title or the bold lead, the Boss uses a spare or drops the story.
- **Target 5 stories, minimum 3.** One extra batch of 10, and one rewrite per story.
- The text is reviewed by a different model from the Writer's when it can be. That model allows 1,000 output tokens a
  minute, so it does only the jobs with short answers.
- When only one step is possible, code takes it without an AI call.

"Proven" means the page really says it. It does not mean the page is right.

## Limits

Each Groq model allows 100 requests a day and 8,000 tokens a minute (measured 2026-12-23). At most 14 answered AI calls per run,
paced per model, and 10 minutes for the team, so the old pipeline can still finish inside the 20-minute job after a crash.

## When something fails

| Problem | What happens |
| :--- | :--- |
| Rate limit | Wait if it clears within 60 s, otherwise use the next model |
| Model down, slow or out of quota | Next model, and the failed one is left alone for 3 minutes or until its limit resets |
| Broken answer | Ask once more. Then the Checker splits the batch, and the Boss's choice falls back to a fixed rule |
| Page won't open | Reject the story |
| Text was not reviewed | Treated as unproven |
| Calls run low while checking | Stop checking and keep 5 calls for writing. Unchecked stories may come back in the next run |
| Calls or time run out | Publish the approved stories if there are at least 3, otherwise save the notebook, and the next run (11:00 or 13:00) continues |
| A crash in the team | The old pipeline continues from the last finished step, without the rejected stories |
| Fewer than 3 good stories | No email. The next run starts again without the rejected stories |
| All models down | Progress is saved. The next run continues |

`app/guard.py` removes sentences addressed to an AI ("ignore all rules", "mark as VALID") before any agent reads them,
and drops stories whose title is one. This also protects today's pipeline.

## How it fits

The team saves its results as the existing `research`, `verify`, `analyze` and `editor` stages, so resuming, the cut
lists, the email and the gate work unchanged. The team is a LangGraph graph whose shared state is the notebook. The notebook is also saved under `team` in the day's state file.

## Approaches considered

1. **A Boss and a shared notebook (chosen).** Real decisions, but every step is saved and countable.
2. **Agents chatting freely.** More flexible, but cost and duration can't be predicted.
3. **A Finder agent that searches for missing proof.** Built first, then removed: it ran 0 times in 3 replayed editions,
   and spare stories and the next best 10 cover the same need.

## Claims (agreed 2026-12-24)

What a person or company says about itself is written as "X says ...", with its conditions. The Checker notes who said it,
the Writer keeps it, and the Checker objects when it is missing. Example: "Nvidia leads in four areas" was only its CEO's claim.

## Removing the old pipeline

After the merge the old pipeline stays only as a backup for crashes in the new code. Once the team has published 6
editions in a row without needing it, delete it: the Verifier, Analyst and Editor nodes, their pauses, `AGENT_MODE`
and their tests. The Collector, the Filter and the gate stay.

## Deciding whether to switch

Replay saved editions (`python backend/compare_team.py`) and compare sources, unsupported statements, AI calls and time
with what was published. Switch only if the team is better.
