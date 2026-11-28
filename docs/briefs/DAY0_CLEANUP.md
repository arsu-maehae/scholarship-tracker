# Day 0 brief — inspect and stabilise the branch before new work

Paste everything below the line into Claude Code, started from the project root.

---

Before any new feature work, help me get this repository into a clean, committed, verified state. Do not write new features in this task.

## Rules for this task

- Do not discard, restore, reset, stash, delete or overwrite anything without asking me first and showing exactly what would be lost.
- Never print `.env` or any secret. Never reset the database or delete the Docker volume.
- Do not merge into `main`, force-push or rewrite history.
- Ask before every commit and before pushing.

## Step 1 — Read and report the current state (no changes)

1. Read `AGENTS.md`, `docs/CODEX_HANDOFF.md` and `docs/SCHOLARSHIP_TRACKER_BUILD_PLAN.md`.
2. Run and summarise:
   - `git status --short --branch`
   - `git log -5 --oneline` and `git log origin/feat/personal-scholarship-tracker..HEAD --oneline` (the unpushed commit)
   - `git diff --stat`
3. For each modified, deleted and untracked file, explain in one or two plain sentences what the change does.
4. In particular explain:
   - Why `backend/gemini_client.py`, `backend/official_page.py` and `docs/GEMINI.md` are deleted, what they did, and whether anything still imports or references them (search the whole repo).
   - What `backend/migrations/versions/2a0b2c3d4e5f_add_source_review.py` adds, and whether `models.py` matches it.
   - Whether `.env.example` contains only placeholders (show the diff of that file only; it must not contain real keys).
5. Tell me whether these changes look like one finished piece of work, several pieces, or an unfinished task. List anything that looks incomplete or broken.

Then STOP and wait for my decisions (keep or restore the Gemini files, and how to group commits).

## Step 2 — Verify after my decisions

From `backend` (Windows paths):

```powershell
.\.venv\Scripts\python.exe -m alembic heads
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_import_catalogue_json.py -v
```

- `alembic heads` must show exactly one head. If there are two, stop and explain; do not create a merge migration without asking.
- If the database is behind, show me the pending migration and ask before running `alembic upgrade head`.
- Preview the catalogue import (`import_catalogue_json.py data/scholarships.json`, no `--apply`) and report the result.

From `frontend`: `npm run build` and `npm run lint`.

Start the backend and check `/health`, `/health/db` and the tracker endpoints in `/docs` respond. Report exactly which checks ran, passed, failed or could not run.

## Step 3 — Commit and push (after my approval)

1. Propose focused commits (for example: migration + model, tracker backend + tests, frontend, docs), each with a clear message. Stage files explicitly; never `.env`, `.venv`, `node_modules`, `dist` or `__pycache__`.
2. Show `git diff --cached --stat` for each commit before making it.
3. After I approve, push `feat/personal-scholarship-tracker` to origin. Do not open or merge a PR unless I ask.

## Step 4 — Add the planning files

I have added (or will add) `CLAUDE.md`, `docs/PLAN.md`, `docs/REVIEW_CHECKLIST.md` and `docs/briefs/`. Check they exist, then:

- Compare `docs/PLAN.md` with `docs/SCHOLARSHIP_TRACKER_BUILD_PLAN.md` and list where they conflict or overlap. Do not edit either; just report.
- Commit the new planning files separately after my approval, and push.

## Step 5 — Final report

Give me a short summary I can paste into my planning chat:

- Current branch, latest commit hash, push state, Alembic head.
- What features exist now (catalogue search, tracker, source review, any AI features), with the main files and API endpoints for each.
- Which checks passed.
- Anything unfinished, risky or worth fixing next.
- Update `docs/CODEX_HANDOFF.md` with a dated note about this cleanup (ask before committing it).
