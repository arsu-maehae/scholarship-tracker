# Day 1 brief — restore catalogue search, catalogue deadlines, "Add to my tracker"

Replaces the earlier Day 1 brief. Start Claude Code from the project root, then say:
"Read docs/briefs/DAY1_DEADLINES.md and follow it. Plan first and wait for my approval."

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md and docs/PLAN.md (v2). Check `git status`, make sure `feat/personal-scholarship-tracker` is up to date with origin, and create branch `feat/catalogue-search-deadlines` from it. Stop and tell me if there are local changes (except the known no-content `backend/main.py` entry).

## Goal

The app gets two parts (see PLAN.md): the existing private tracker, and a public catalogue search. Today: bring catalogue search back onto this branch, add application dates to catalogue scholarships, and link the two with "Add to my tracker". The tracker's existing behaviour, routes and local-only write guard must keep working unchanged.

Do NOT add or guess dates for existing catalogue records; they stay unset until I verify them. Do not touch the restart worktree.

## 0. Docs first (small commit)

- `AGENTS.md`: say `docs/PLAN.md` is the roadmap for this week and `docs/SCHOLARSHIP_TRACKER_BUILD_PLAN.md` is kept for history. Keep all other rules.

## 1. Restore catalogue search (from `main`)

- Compare `main` with this branch for `GET /api/schemes`, `/api/filter-options`, `/api/scholarships` (backend) and the search UI (frontend, including `countries.ts` and `filters.css` if removed). Restore them with the same behaviour as on `main`: published-only, AND filters, `field_match`, pagination.
- Put catalogue routes in their own module (e.g. `backend/catalogue.py`, an APIRouter) so `main.py` stays small, like `tracker.py`.
- Frontend: a simple top-level switch between "Find scholarships" (catalogue) and "My applications" (tracker). No router library needed today. Keep the tracker UI as it is; move code into separate components/files only where it keeps `App.tsx` manageable.
- Catalogue routes are read-only and need no write guard.

## 2. Catalogue deadline fields (Alembic migration, down_revision `2a0b2c3d4e5f`)

- `scholarships.application_opens` DATE NULL, `scholarships.application_deadline` DATE NULL, `scholarships.deadline_note` TEXT NULL.
- Named check constraint `ck_scholarships_application_dates` (`application_opens <= application_deadline` when both set); index on `application_deadline`.
- Write upgrade/downgrade by hand with explicit names; update `models.py`. `alembic heads` must show one head and `alembic check` must pass afterwards.

## 3. Importer

- Accept the three optional properties: real `YYYY-MM-DD` dates (past dates allowed), `deadline_note` nonblank text up to 2000 characters or null.
- Reject opens later than deadline, checked after merging with the existing row. Omission preserves, explicit null clears, new records default to null.
- Tests: valid, invalid date, opens after deadline (in one record and after merging), omission preserves, null clears. All 17 existing tests keep passing.

## 4. Catalogue API

- Items also return `application_opens`, `application_deadline`, `deadline_note`, `source_key`.
- New optional filters (AND with the rest): `closing_within_days` (1–365; deadline between today and today+N; excludes unknown deadlines only when used), `hide_past_deadlines` (bool; unknown deadlines stay), `sort` = `relevance` (default) | `deadline` (soonest first, unknown last, then id).
- "Today" comes from one replaceable function using the Asia/Bangkok date (match the tracker dashboard). Deadline time zones live in `deadline_note`.
- Bump the API version from 0.3.0 to 0.4.0.
- Extend `tests/test_postgresql_integration.py`: migration to the new head, fields round-trip through the importer, the three new parameters with fixed dates and a patched "today".

## 5. Catalogue UI

- Card: "Applications open" / "Deadline" dates (e.g. 15 Jan 2027) plus `deadline_note`; unknown → "Deadline not confirmed — check the official website".
- Badge: "Closes in N days" for 0–30 days; "Deadline passed" when before today; none when unknown.
- Filters with the existing draft → "Find scholarships" pattern and Reset: "Closing within" (Any, 30, 60, 90 days), "Hide past deadlines", "Sort by" (Relevance, Soonest deadline).

## 6. "Add to my tracker"

- Button on each catalogue card. It calls the existing `POST /api/applications` from the frontend (respecting the tracker's origin/header guard), pre-filling what the tracker supports: title, scheme, official URL, cycle/intake, and the catalogue deadline as an official deadline when known.
- If the tracker's duplicate check rejects it (409), show "Already in your tracker" with a way to open it. Success → confirmation and a link to "My applications".
- Read `tracker.py` first and map fields honestly; anything without a matching tracker field is left out, not invented. Add a backend test if any tracker code changes; ideally none needs to.

## 7. Docs

- `docs/CODEX_HANDOFF.md`: dated milestone note (restored search, new fields, add-to-tracker, new Alembic head).
- Do not change scholarship facts or `last_checked` values.

## Checks to run and report

From `backend`:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic heads
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_import_catalogue_json.py -v
.\.venv\Scripts\python.exe import_catalogue_json.py data/scholarships.json
```

Show me the pending migration before running `upgrade head` on my real database. The import preview must show only UNCHANGED records. Run the PostgreSQL integration test on a temporary database as you did on Day 0. From `frontend`: `npm run build` and `npm run lint`. Start the backend and confirm the catalogue endpoints and tracker reads respond.

## Finish

Focused commits (docs; migration + model; importer + tests; catalogue API + tests; frontend search + deadlines; add-to-tracker; handoff). Show `git diff --stat feat/personal-scholarship-tracker`, explain the change in plain English for an interview, then ask me before pushing. After I approve: push and open a PR into `feat/personal-scholarship-tracker` (not `main`). Don't merge it.
