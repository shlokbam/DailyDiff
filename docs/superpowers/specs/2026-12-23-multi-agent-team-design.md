# Multi-Agent Editorial Team: Design

**Date:** 2026-12-23
**Status:** Live for scheduled editions from 2026-12-28 (`AGENT_MODE=team` in the workflow turns it on).

## Why

Today's agents run once each, in a fixed order. Nobody compares the finished text with the source, and nobody can send
work back. In the first trial the Writer added small claims of its own, such as "affecting hiring pipelines".

**Goals:** text that is proven sentence by sentence, stories from more sources, inside free-tier limits, never less checked than today.
**Not goals:** more topics, a website change, letting an agent past the publish gate.

## The flow

```mermaid
flowchart LR
    S[Collector] --> F[Filter] --> C[Checker: accept or reject]
    C --> B{Boss}
    B -->|too few good stories| N[Next best 10] --> C
    B -->|picks up to 5| W[Writer] --> R[Checker: correct every sentence]
    R --> B
    B -->|fix one story, or use a spare| W
    B -->|all proven| G{Code gate} --> P[Website and email]
    B -->|fewer than 3| X[Try again later]
```

| Name | In the code | Does | Uses AI |
| :--- | :--- | :--- | :--- |
| Collector | `scout.py` | Finds 50 to 60 headlines from fixed sources | No |
| Filter | `skeptic.py` | Scores up to 45, passes on the best 10 and the next best 10 | Yes |
| Checker | `newsroom.py` | Accepts or rejects each story, later corrects every sentence against the article | Yes |
| Boss | `newsroom.py` | Picks the final 5 and decides what happens to a story with a problem | Yes, when there is a choice |
| Writer | `newsroom.py` | Writes each story from the article, with an exact quote for every sentence | Yes |
| Gate | `run_agent.py` | Final rules: links, numbers, missing fields, at least 3 stories | No |

Collector and Filter are a fixed pipeline. The Boss can send work back in two places: before writing (next best 10) and
after writing (rewrite, spare or drop).

## Rules

- **Fair sources.** In 25 saved editions, 345 stories from Product Hunt, Reddit and new releases were found and 0 kept,
  because code kept the first 10 answers. Now the Filter sees GitHub 7, Hacker News 14, Show HN 5,
  Dev.to 5, freeCodeCamp 5, Real Python 3, Stack Overflow Blog 2, GitHub Blog 2, new releases 2 (unused places are shared), and scores each story. At most 3 per source in
  each 10 and 2 in the final 5. That last limit gives way only to reach 3 stories. Today's pipeline follows this too.
- **Sources replaced (2026-12-23).** Product Hunt refuses our requests for its pages (403) and Reddit's feed returned 404, so
  nothing from them could be proven. Show HN, Real Python, the Stack Overflow Blog and the GitHub Blog take their place.
- **Proof** is a word-for-word quote that code finds in the page. A sentence without one is removed before anyone reads it.
- **The Checker compares, then corrects.** It gets each sentence, its quote and the text around it, plus the article's own
  warnings. It writes what the article says and what a reader of the sentence would believe. If they agree, the Writer's
  sentence is published as it is. If not, the Checker's correction is published, or the sentence is removed.
- **The headline is the source's own,** so it can't add a claim.
- **Unproven text is never published.** The Boss can choose rewrite, spare or drop, but can't overrule the Checker.
- **One bad sentence doesn't cost a story.** It is left out. With fewer than 2 sentences or no reason to read, the Boss decides.
- **Target 5 stories, minimum 3.** One extra batch of 10, and one rewrite per story.
- The text is reviewed by a different model from the Writer's when it can be. That model allows 1,000 output tokens a
  minute, so it does only the jobs with short answers.
- When only one step is possible, code takes it without an AI call.

"Proven" means the page really says it. It does not mean the page is right.

## Limits

Each Groq model allows 100 requests a day and 8,000 tokens a minute (measured 2026-12-23). At most 20 answered AI calls per run,
paced per model, and 10 minutes for the team, so the old pipeline can still finish inside the 20-minute job after a crash.

## When something fails

| Problem | What happens |
| :--- | :--- |
| Rate limit | Wait if it clears within 60 s, otherwise use the next model |
| Model down, slow or out of quota | Next model, and the failed one is left alone for 3 minutes or until its limit resets |
| Broken answer | Ask once more. Then the Checker splits the batch, and the Boss's choice falls back to a fixed rule |
| Page won't open | Reject the story |
| Text was not reviewed | Treated as unproven |
| Calls run low while checking | Stop checking and keep 11 calls for writing. Unchecked stories may come back in the next run |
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

What a person or company says about itself is written as "X says ...", with its conditions. The Writer says who
claims it, and the Checker adds it when it is missing. Example: "Nvidia leads in four areas" was only its CEO's claim.

## Why the Writer reads the article (2026-12-25)

Until now the Checker wrote short facts from about 13% of a page, and the Writer saw only those. A wrong fact then became a
wrong story: "exported with penv" was the opposite of what the article said. Stricter rules did not help. On 18 known right
and wrong sentences, two models that judged a sentence next to its quote still missed the penv mistake, even while
restating the article correctly. Asked to correct the sentences instead, the reviewer fixed or removed all 7 wrong ones and
also removed 1 of 11 good ones. So the notes are gone, and the Checker corrects.

## After the first live edition (2026-12-28)

The first edition was accurate, but had 4 stories, all tutorials, from 2 sources. What changed:

- **News gets places.** The Filter labels each story news, tool or guide, and keeps up to 5 of its 10 places for news. The Boss
  puts up to 2 news stories first in the final 5, when good ones exist.
- **Menus are skipped.** The page reader drops navigation and lists of links. Three good stories had been rejected because
  only the site's menu was read.
- **Topping up to 5.** With 3 or 4 usable stories, the Boss checks up to 5 more from the reserve, once, if enough calls are left.
- **Clearer text.** The Writer leads with the news and explains difficult terms. Code removes sentences that repeat another one.
- **No promotion.** An author's own product isn't recommended, and disclosure lines are always shown to the Checker.
- **Smaller corrections.** The Checker returns a right sentence word for word. On the 18 known sentences it fixed all 7 wrong
  ones and removed none of the 11 good ones.
- **Expert-only papers are rejected.** A rehearsal made an attack on a reduced SHA-512 sound like an attack on the real one.

## After the rehearsal of 2026-12-29

- **The page decides, not the model's memory.** The Checker had rejected a true story about TypeScript 7.1 as "false claims".
  It now gets today's date, and only the page can contradict a headline.
- **A story keeps its news.** When the first sentence is removed, the Boss gets the story back, as long as a rewrite or a
  spare is possible. Before, a FastAPI story was finished without saying what was new.
- **More Hacker News.** The Collector takes the top 30, not 15, without links our reader can't open (X, New York Times). The Filter
  sees up to 14 of them, and fewer new GitHub projects.

- **The Checker compares before it corrects.** It had reworded 17 of 21 sentences in a rehearsal, mostly by copying the article.
  Now code keeps the Writer's sentence when the Checker finds no difference in meaning: 11 of 21 stayed the same on those
  stories. On 25 known sentences it kept 11 of 13 good ones word for word and fixed or removed 11 of 12 wrong ones.
  Known weak spot: a correction can drop who made a product.
- **Good news isn't lost to our own rules.** A quote keeps the % or + after its last number, "number two" supports "No. 2", and
  a fact that "why it matters" says again is left out instead of the whole story. A rehearsal had lost two news stories to these.

## After the edition of 2026-12-30

The edition had no wrong facts, but the two biggest stories were dropped, and a true story was called false again.

- **"Why it matters" can't cost a story.** If only that line fails, only that line is written again. If it can't be, a checked fact
  takes its place when there are more than 2.
- **A rejection needs proof.** To call a story false or fake, the Checker copies the line that shows it. Without a real quote, or
  when its reason rests on its own memory ("non-existent"), code keeps the story.
- **The text must give the headline's main point.** The Checker compares the finished text with the headline. For news, code also counts
  how many of the headline's words the text has. The Writer and the Checker now get the passage that matches the headline, wherever it is on the page.
- **No pointing to things we don't show,** such as "the rule below".
- **Headlines in another script are left out** before the Filter, because we publish the source's own headline.
- **An author's own business is mentioned** when the article has a disclosure.

## Removing the old pipeline

After the merge the old pipeline stays only as a backup for crashes in the new code. Once the team has published 6
editions in a row without needing it, delete it: the Verifier, Analyst and Editor nodes, their pauses, `AGENT_MODE`
and their tests. The Collector, the Filter and the gate stay.

## Deciding whether to switch

Replay saved editions (`python backend/compare_team.py`) and compare sources, unsupported statements, AI calls and time
with what was published. Switch only if the team is better.
