# Outside Scheduler Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Editions are named after the IST date and only produced on Mon/Wed/Fri (IST), with a manual `edition_date` override, so runs triggered on time by cron-job.org — and late GitHub backup runs — can never publish twice or on the wrong day.

**Architecture:** A pure function in `run_agent.py` resolves the edition date from the current time and an optional `EDITION_DATE` env var; `main()` exits 0 before touching anything on a non-edition day. The workflow passes its new `edition_date` input through as `EDITION_DATE` and uses the IST date in its commit message. cron-job.org itself is configured by the user (no code).

**Tech Stack:** Python 3.12 stdlib `datetime`, pytest, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-11-outside-scheduler-design.md`

## Global Constraints

- IST is fixed UTC+05:30 (no DST): `timezone(timedelta(hours=5, minutes=30))`. No new dependency.
- Edition days: Monday, Wednesday, Friday in IST (`weekday()` 0, 2, 4).
- Override: env var `EDITION_DATE`, format `YYYY-MM-DD`; empty string means "no override". When given, the weekday check is skipped.
- Workflow input name: `edition_date` (optional, string). Keep the existing three `schedule` crons.
- Offline tests only: `PYTHONPATH=backend .venv/bin/python -m pytest tests -m "not live" -q`.

## Review Focus

- **Empty override from the workflow:** cron-job.org's dispatch sends no inputs, so `${{ inputs.edition_date }}` is `""`. Expected: treated exactly like no override (IST date + weekday check). Test in Task 1.
- **Malformed override** (`"2026-12-32"`, `"tomorrow"`): Expected: the run fails loudly (non-zero exit) before any work or file write — never publishes under a garbage date. Test in Task 1.
- **IST midnight boundary:** Wed 18:29 UTC is Wed 23:59 IST (edition day); Wed 18:31 UTC is Thu 00:01 IST (not). Test in Task 1.
- **Non-edition day leaves no trace:** Expected: no graph built, no state/runs/history files written, exit 0. Test in Task 1.
- **Existing runner tests depend on "today":** `tests/test_resume.py` and `tests/test_gate.py` call `main()` on whatever day CI runs; after this change they would exit early on Tue/Thu/Sat/Sun. Expected: they pin the edition via `EDITION_DATE` and pass on any day. Handled in Task 1.

---

### Task 1: Edition date in IST with override

**Files:**
- Modify: `backend/run_agent.py` (constants near `WAKE_TIMEOUT_SECONDS`; `main()` lines ~261-262)
- Modify: `tests/test_resume.py` (`_today()` and `env` fixture), `tests/test_gate.py` (`env_overrides` in each test)
- Test: `tests/test_edition_date.py` (new)

**Interfaces:**
- Produces:
  - `IST = timezone(timedelta(hours=5, minutes=30))`
  - `EDITION_WEEKDAYS = {0, 2, 4}`
  - `resolve_edition_date(now: datetime, override: Optional[str]) -> Optional[str]` — `override` non-empty → validated with `datetime.strptime(override, "%Y-%m-%d")` (raises `ValueError` if malformed) and returned as-is; otherwise `now` converted to IST: its `YYYY-MM-DD` if the IST weekday is in `EDITION_WEEKDAYS`, else `None`.
  - `main()`: first statement resolves `date_str = resolve_edition_date(datetime.now(timezone.utc), os.getenv("EDITION_DATE"))`; on `None` logs `"<IST date> is not an edition day (Mon/Wed/Fri IST). Nothing to do."` and returns before `init_db()`. A `ValueError` is not caught (the run fails).

- [ ] **Step 1: Write failing tests** in `tests/test_edition_date.py`:
  - `test_wednesday_morning_ist_is_wednesday_edition`: `resolve_edition_date(datetime(2026, 12, 9, 3, 30, tzinfo=timezone.utc), None) == "2026-12-09"`.
  - `test_ist_midnight_boundary`: Wed `2026-12-09 18:29 UTC` → `"2026-12-09"`; Wed `2026-12-09 18:31 UTC` → `None` (Thursday in IST).
  - `test_non_edition_days_return_none`: Tue `2026-12-08 05:00 UTC`, Sat `2026-12-12 05:00 UTC` → `None`.
  - `test_override_skips_weekday_check`: Tuesday time with override `"2026-12-08"` → `"2026-12-08"`.
  - `test_empty_override_is_ignored`: Tuesday time with override `""` → `None`; Wednesday time with `""` → `"2026-12-09"`.
  - `test_malformed_override_raises`: `"2026-12-32"` and `"tomorrow"` → `pytest.raises(ValueError)`.
  - `test_main_on_non_edition_day_does_nothing(tmp_path)`: with `EDITION_DATE=""`, `run_agent.datetime` patched so `now()` returns Tue `2026-12-08 05:00 UTC`, and `run_agent.DATA_DIR`, `init_db`, `create_agent_graph` patched → `main()` returns normally; `init_db` and `create_agent_graph` not called; `tmp_path` stays empty.
  - `test_main_with_malformed_override_fails_before_work`: `EDITION_DATE="tomorrow"` → `pytest.raises(ValueError)` from `main()`; `init_db` not called.

- [ ] **Step 2: Run** `PYTHONPATH=backend .venv/bin/python -m pytest tests/test_edition_date.py -q` — Expected: collection error, `cannot import name 'resolve_edition_date'`.

- [ ] **Step 3: Implement** `IST`, `EDITION_WEEKDAYS`, `resolve_edition_date` and the `main()` change. Patching `datetime` in the test means `main()` must call `datetime.now(...)` through the module-level `datetime` name it already imports.

- [ ] **Step 4: Pin existing runner tests** — in `tests/test_resume.py`, `_today()` returns the constant `"2026-12-09"` and the `env` fixture's `patch.dict` adds `"EDITION_DATE": "2026-12-09"`; in `tests/test_gate.py` add `"EDITION_DATE": "2026-12-09"` to each `env_overrides`.

- [ ] **Step 5: Run** `PYTHONPATH=backend .venv/bin/python -m pytest tests -m "not live" -q` — Expected: all pass (78 existing + 8 new = 86).

- [ ] **Step 6: Commit** (only if the user asks) `git add backend/run_agent.py tests/ && git commit -m "feat(pipeline): name editions by IST date, skip non-edition days, allow EDITION_DATE override"`

---

### Task 2: Workflow input, IST commit date, docs

**Files:**
- Modify: `.github/workflows/thrice_weekly_brief.yml` (`workflow_dispatch`, run step `env`, commit step)
- Modify: `README.md` (CI/CD table row, Reliability "Same-day retries" bullet, env var list)

- [ ] **Step 1: Workflow** — `workflow_dispatch` gets `inputs.edition_date` (`description: "Edition date YYYY-MM-DD (optional; defaults to today in IST, Mon/Wed/Fri only)"`, `required: false`, `type: string`). The "Run LangGraph Agent Pipeline" step's `env` gets `EDITION_DATE: ${{ inputs.edition_date }}`. The commit message uses `$(TZ=Asia/Kolkata date +'%Y-%m-%d')`. Add a comment above the `schedule` crons: primary trigger is cron-job.org via `workflow_dispatch`; these crons are a late-running backup.

- [ ] **Step 2: Verify** `.venv/bin/python -c "import yaml; d=yaml.safe_load(open('.github/workflows/thrice_weekly_brief.yml')); print(d[True]['workflow_dispatch']['inputs']['edition_date']['required'], [s['cron'] for s in d[True]['schedule']], d['jobs']['run-pipeline']['steps'][3]['env']['EDITION_DATE'])"` prints `False ['30 3 * * 1,3,5', '30 5 * * 1,3,5', '30 7 * * 1,3,5'] ${{ inputs.edition_date }}`.

- [ ] **Step 3: README** — CI/CD row: triggered by cron-job.org (`workflow_dispatch`) at 09:00/11:00/13:00 IST, GitHub `schedule` kept as backup; editions named by IST date; runs on non-edition days exit. Add `EDITION_DATE` to the optional env vars in the `.env` example (`# EDITION_DATE=2026-12-09  # force a specific edition`).

- [ ] **Step 4: Run** `PYTHONPATH=backend .venv/bin/python -m pytest tests -m "not live" -q` — Expected: 86 passed (`test_no_fake_results.py` scans `.md`/`.yml`).

- [ ] **Step 5: Commit** (only if the user asks) `git commit -am "ci: accept edition_date input, IST commit date; document cron-job.org trigger"`

After both tasks: give the user the cron-job.org + fine-grained token setup steps from the spec's Design §1.
