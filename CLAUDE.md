# Claude Code instructions

@AGENTS.md

The project rules live in AGENTS.md (imported above) so Codex and Claude Code share one copy. Additional notes for Claude Code:

## Start of every session

1. Read `docs/CODEX_HANDOFF.md` (dated state) and `docs/PLAN.md` (current week plan).
2. Run `git status --short --branch`, `git branch --show-current` and `git log -5 --oneline`. Report anything unexpected before editing.
3. For a new task, propose a short plan first and wait for approval before changing files.

## Environment (Windows, PowerShell)

- Project root: `C:\Users\s6601\work\scholarship-tracker`
- Python: `backend\.venv\Scripts\python.exe` (run Python commands from `backend`)
- Database: `docker compose up -d db --wait` from the root (PostgreSQL on 127.0.0.1:5433)
- Backend: `.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000`
- Frontend: `npm run dev` / `npm run build` from `frontend`
- Importer tests: `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_import_catalogue_json.py -v`
- Migrations: `.\.venv\Scripts\python.exe -m alembic upgrade head` (and `alembic current` to check)

Do not start a second dev server if one is already running on 5173 or 8000; ask.

## Working style

- One task per session, one feature branch per task (`feat/<short-name>`), small meaningful commits.
- Run the relevant checks before saying a task is done, and report exactly which commands ran and their results.
- Never merge into `main`, force-push, reset the database or delete the Docker volume.
- Never print `.env` or secrets. Never invent scholarship facts, deadlines or review dates.
- At the end of a task: update `docs/CODEX_HANDOFF.md`, show `git diff --stat`, and explain the change in plain English the owner can repeat in an interview.
