# Day 1 brief — application deadline fields

Paste this into Claude Code from the project root. Ask it to plan first; approve the plan before it edits files.

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md and docs/PLAN.md. Check git status, then create branch `feat/application-deadlines` from an up-to-date `main` (do not discard local changes; stop and tell me if there are any).

## Goal

Add application dates so users can see when to apply and filter by upcoming deadlines. Unknown dates must stay visibly unknown. Do NOT add or guess dates for the existing five records; their dates stay unset until I verify them.

## 1. Database (new Alembic migration, down_revision `de4ceda7784b`)

- `scholarships.application_opens` DATE NULL
- `scholarships.application_deadline` DATE NULL
- `scholarships.deadline_note` TEXT NULL (time, time zone, or why the date is unknown)
- Named check constraint `ck_scholarships_application_dates`: both null-safe, `application_opens <= application_deadline` when both are set
- Index on `application_deadline`
- Write upgrade and downgrade by hand with explicit names (no unnamed constraints). Update `models.py` to match.

## 2. Importer (`backend/import_catalogue_json.py`)

- Accept the three new optional properties. Dates: `YYYY-MM-DD`, real calendar dates (past deadlines are allowed: they are history). `deadline_note`: nonblank text up to 2000 characters, or null.
- Reject `application_opens` later than `application_deadline`, checked AFTER merging with the existing database row (so updating one side cannot create an invalid pair).
- Omitted properties preserve existing values; explicit null clears them (same rules as other fields). New records default all three to null.
- Tests in `tests/test_import_catalogue_json.py`: valid dates accepted; invalid date rejected; opens after deadline rejected (both in one record and after merging with the DB); omission preserves; null clears. Keep all 17 existing tests passing.

## 3. API (`backend/main.py`, bump version to 0.3.0)

- Return `application_opens`, `application_deadline`, `deadline_note` and `source_key` in each item.
- New query parameters (all optional, other filters stay AND):
  - `closing_within_days` (int 1–365): deadline between today and today + N, inclusive. Records without a deadline are excluded only when this filter is used.
  - `hide_past_deadlines` (bool, default false): exclude records whose deadline is before today; records with no deadline stay.
  - `sort`: `relevance` (default, current ordering) or `deadline` (soonest first, unknown deadlines last, then id).
- "Today" comes from one small function so tests can replace it. Use the server's local date and document that deadline time zones live in `deadline_note`.
- Extend `tests/test_postgresql_integration.py`: migrations reach the new head; the new fields round-trip through the importer; `closing_within_days`, `hide_past_deadlines` and `sort=deadline` behave as specified (use fixed dates and a patched "today").

## 4. Frontend (`frontend/src/App.tsx`, CSS as needed)

- Add the new fields to the `Scholarship` type.
- Card: show "Applications open: <date>" and "Deadline: <date>" in a readable format (e.g. 15 Jan 2027) plus `deadline_note` when present. No deadline → "Deadline not confirmed — check the official website".
- Badge: "Closes in N days" when the deadline is 0–30 days away; "Deadline passed" when before today. No badge when unknown.
- Filters (same draft → "Find scholarships" pattern as the others, included in Reset): "Closing within" select (Any, 30, 60, 90 days), "Hide past deadlines" checkbox, "Sort by" select (Relevance, Soonest deadline).
- `npm run build` and `npm run lint` must pass.

## 5. Docs

- Add the new fields to the importer section of `docs/CODEX_HANDOFF.md`, with a dated milestone note.
- Do not change any scholarship facts or `last_checked` values in `data/scholarships.json`.

## Checks to run and report

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_import_catalogue_json.py -v
.\.venv\Scripts\python.exe import_catalogue_json.py data/scholarships.json
```

The preview must show 5 UNCHANGED. From `frontend`: `npm run build` and `npm run lint`.

If an isolated empty `scholarship_tracker_test` database is available, also run `test_postgresql_integration.py` (never against the real catalogue). Otherwise say it was not run locally; CI will run it.

## Finish

Commit in focused steps (migration + model, importer + tests, API + tests, frontend, docs). Show `git diff --stat main`, then explain in plain English what changed and why, in a way I can repeat in an interview. Ask me before pushing.
