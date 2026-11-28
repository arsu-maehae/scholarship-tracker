# Scholarship Tracker - continuation handoff

The owner requested a manual scholarship tracking app only. The previous URL intake, Gemini extraction, discovery and refresh work is retired for now, not forbidden; `docs/PLAN.md` is the direction from 28 November 2026 (see the note below). Keep the local app, personal records, source references, existing catalogue, and Alembic history. Never reset the database or expose credentials.

Work is on `feat/personal-scholarship-tracker`; the tracker and cleanup changes were committed and pushed through `cb587bf` on 28 November 2026. Revision `2a0b2c3d4e5f` was already applied locally and must remain in migration history. Previously saved source snapshots remain available; users add and edit scholarship details manually. The ignored root `.env` has Gemini disabled, and its existing key is retained without being displayed.

The tracker supports application records, notes, progress, deadlines, tasks, archive and restore. The scholarship details view has sections for overview, funding, programme, process, progress and tasks. Browser walkthrough and final milestone verification remain pending; see the scope note in the build plan.

## 28 November 2026 - Day 0 cleanup

Committed and pushed: `fa668b2` (retire Gemini extraction), `657c258` (detail fields and source snapshots, revision `2a0b2c3d4e5f`), `5595840` (sectioned details view), `cb587bf` (docs and database env example). GitHub Actions passed for `cb587bf` (backend and frontend jobs).

Verified locally before committing: one Alembic head and database current at `2a0b2c3d4e5f`; `alembic check` found no differences; 17 importer tests; PostgreSQL integration test on a temporary database; import preview of `data/scholarships.json` showed 5 unchanged; frontend build and lint; health, docs and tracker read endpoints. The local database had no applications.

Direction: `docs/PLAN.md` (v2, `cbdf276`) governs this week. The base branch is `feat/personal-scholarship-tracker`. Day 1 follows the rewritten `docs/briefs/DAY1_DEADLINES.md` in a new session. AI extraction returns on Day 4; `f134de0` holds the old Gemini client and fetcher for reference.

Restart review (28 November, read-only): `restart/scholarship-tracker` (`caec967`) passed its backend and frontend tests on an exported copy with a temporary PostgreSQL 18 cluster, uses no AI or paid service, and has no catalogue search. Owner decision:

- Bring over later (Days 3-5): `official_page.py`, `html_blocks()` and the pattern extraction.
- Leave behind: its tracker, checker, student profile and revisions `3a0b2c3d4e5f` to `8a0b2c3d4e5f`. Never copy its `models.py`.
- Keep its worktree and Docker volume.

Open items:

- This branch has no catalogue search API or UI yet. Day 1 restores it from `main`.
- `AGENTS.md` still names `docs/SCHOLARSHIP_TRACKER_BUILD_PLAN.md` as the plan to follow. The Day 1 brief fixes this first.
- For catalogue "today", use Asia/Bangkok as the Day 1 brief says (owner decision). This branch has no "tracker dashboard" code to match; the tracker screen uses the browser's local date.
- The brief asks for a PR, but the GitHub CLI (`gh`) is not installed.
- Day 6: merge into `main` after CI passes, before enabling the cron, because scheduled workflows run only from the default branch (now in `docs/PLAN.md`).
- Before Day 3: `official_page.py` takes the first address in sorted order, which may be IPv6 and fail on GitHub's runners (from reading the code, not tested).
- `intake.py` and `test_intake.py`, behind the build plan's "12 mocked intake checks", are not in Git history; only compiled leftovers remain. Not recreated.
- The duplicate check now applies when the cycle is blank (0 affected records on 28 November). Follow up with a test.
- The details view can still show saved source evidence, but no screen creates it. "Back to applications" discards unsaved edits without warning.
- `README.md` is empty. Browser walkthrough not done.
