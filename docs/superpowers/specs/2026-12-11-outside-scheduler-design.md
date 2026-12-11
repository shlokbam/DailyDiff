# Outside Scheduler for the Pipeline — Design (short)

**Date:** 2026-12-11
**Status:** Draft, awaiting review

## Why

GitHub's `schedule` trigger runs DailyDiff 10–23 hours late (Wed 2 Dec's edition ran on Thu 3 Dec).
Readers get the "9 am" email in the evening or the next day, and a retry that slips past midnight UTC
could publish and email a second edition, because editions are named after the UTC date a run happens.

## Goal / non-goals

- **Goal:** the run starts within a minute of 09:00, 11:00 and 13:00 IST on Mon/Wed/Fri, and no edition
  is ever published twice or on the wrong day.
- **Non-goal:** moving the pipeline off GitHub Actions; changing retry/resume logic.

## Approaches considered

| Option | Trade-off | Picked |
|---|---|---|
| **cron-job.org** calls GitHub's `workflow_dispatch` API | Free, 10-min setup; a third party holds a token scoped to this repo's Actions | **Yes (user's choice)** |
| Cloudflare Worker cron trigger | Free; token stays in own account; more setup and code to maintain | No |
| Render cron job | Next to the backend, but paid | No |

## Design

1. **cron-job.org** (set up by the user, no code): three jobs, Mon/Wed/Fri at 09:00, 11:00, 13:00,
   timezone Asia/Kolkata. Each sends
   `POST https://api.github.com/repos/shlokbam/DailyDiff/actions/workflows/thrice_weekly_brief.yml/dispatches`
   with headers `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`,
   `X-GitHub-Api-Version: 2022-11-28`, body `{"ref":"main"}`. GitHub answers `204` on success.
   Token: a **fine-grained personal access token**, repository `DailyDiff` only, permission
   **Actions: Read and write**, with an expiry date (renew before it lapses).
2. **Edition date = today's date in IST**, not UTC, computed in `run_agent.py`. If today (IST) is not
   Mon/Wed/Fri, the run logs "not an edition day" and exits 0 without touching anything.
   - A Wednesday retry that lands after midnight IST maps to Thursday → exits. No second edition.
   - Late GitHub-scheduled runs either find the edition already done or land on a non-edition day → exit.
3. **Manual override (my call):** `workflow_dispatch` gets an optional input `edition_date`
   (`YYYY-MM-DD`). When given, it is used as the edition date and the weekday check is skipped, so you can
   still re-run or back-fill a specific edition by hand. cron-job.org sends no input, so it gets rule 2.
4. **Keep the GitHub `schedule` crons as a backup (my call).** With rule 2 they are harmless: they only do
   work if cron-job.org failed and they still land on the right IST day.
5. The workflow's commit message uses the IST date (`TZ=Asia/Kolkata`), to match the edition name.

## Testing

Unit tests (offline): IST date at boundary times (e.g. 18:29 UTC Wed vs 18:31 UTC Wed → Wed vs Thu IST);
non-edition day exits 0 without building the graph or writing data; `EDITION_DATE` override is used and
skips the weekday check; existing tests unaffected. The cron-job.org side is verified by a test run from
its dashboard (expects `204`) and a new run appearing in Actions with event `workflow_dispatch`.

## Left to the builder

How the override reaches `run_agent.py` (an `EDITION_DATE` env var set from the input is the expected way),
and the exact log wording.
