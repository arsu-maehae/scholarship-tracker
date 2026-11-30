# M6 brief — deploy the public catalogue, browser tracker, scheduled page checks

Start Claude Code from the project root (after `/clear`), then say:
"Read docs/briefs/M6_DEPLOY.md and follow it. Plan first and wait for my approval."

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md, docs/PLAN.md and docs/PIPELINE.md. Make sure PR #8 is merged and `feat/personal-scholarship-tracker` is up to date, then create `feat/deploy`. First commit: this brief.

## Goal

Anyone can open a public link and use the catalogue: search, filters, detail pages, Add to calendar, and a private list of their own applications saved in their own browser. Official pages are checked automatically every day. The PostgreSQL tracker with my personal data stays on my PC only.

Zero spending: free tiers only. If any service asks for a payment card or a paid plan, stop and tell me; don't continue around it.

## 1. Production mode (code)

- One setting, e.g. `APP_MODE=public` (default `local`).
- In public mode the tracker routes (`/api/applications…`) are not mounted at all, so personal data endpoints don't exist online. Local mode is unchanged.
- CORS: in public mode allow only the configured frontend origin (`FRONTEND_ORIGIN`), GET only for the catalogue. No wildcard.
- Database connection from one `DATABASE_URL` (with SSL required in public mode), keeping the current separate `POSTGRES_*` variables working locally.
- Frontend reads the API base from `VITE_API_BASE` (empty locally, so the Vite proxy still works).
- Add a backend `Dockerfile` (or a documented start command) suitable for the host; `/health` and `/health/db` for its health check.

## 2. Browser tracker for the public site (code)

- In public mode, "Add to my tracker" becomes "Save to my list": stored in the visitor's browser (localStorage), never sent to the server.
- "My list" view: saved scholarships with status (interested, preparing, submitted, result), a short note, the deadline from the catalogue, and Add to calendar. Remove an item.
- Export and import the list as a JSON file, so a visitor can move it to another device. Validate imported files strictly.
- Clear wording: "Saved only in this browser. Clearing browser data deletes it."
- Wrap storage access in try/catch; work (without saving) if storage is blocked.
- Local mode keeps the existing PostgreSQL tracker exactly as it is.

## 3. Pipeline improvements (code)

- Store snapshot text only when the content hash differs from the previous successful snapshot of that source; otherwise store the row with the hash and no text. Change detection must still work. Migration only if needed (show me first, back up first).
- Safe gzip/deflate support in the fetcher, with a cap on the decompressed size (same 5 MB), so KAUST can be read. Tests for normal, oversized and malformed compressed responses.

## 4. Hosting (I click, you guide)

Propose the free hosts (suggested: Neon for PostgreSQL, Render for the backend, Vercel or Netlify for the frontend; check their current free-tier terms on their official pages first and tell me any limits, such as sleeping after inactivity). Then give me numbered click-by-click steps, one service at a time, and wait after each:

1. Database: create the project, get the connection string. I put it in the host's secret settings and in GitHub Actions secrets myself; never paste it into chat or commit it.
2. Run the Alembic migrations against the new database and load only the public catalogue: schemes, published records, sources (and manual-only list). No tracker data, no snapshots from my PC, no drafts unless needed for sources.
3. Backend: deploy with `APP_MODE=public`, `DATABASE_URL`, `FRONTEND_ORIGIN`. Confirm `/health/db` and a catalogue search work, and that `/api/applications` returns 404.
4. Frontend: deploy with `VITE_API_BASE`. Confirm search, detail, calendar link, Save to my list, and phone width.

If a database role with read-only rights for the API is possible on the free tier, use it for the backend and a separate writer role for imports and the pipeline. Otherwise note it as a follow-up.

## 5. Scheduled page checks

- GitHub runs scheduled workflows only from the default branch. So: open a PR from `feat/personal-scholarship-tracker` into `main`, wait for CI, and I merge it. Then the schedule can run.
- Workflow: once a day, run `pipeline.run` then `pipeline.report` against the hosted database, using the writer secret. Manual trigger (`workflow_dispatch`) too. It never runs extraction or imports.
- Run it once by hand and show me the report. Explain how I see results (the Actions log).

## 6. Docs

- `docs/DEPLOY.md`: architecture (what runs where), settings, how to redeploy, how to update the online catalogue after an import (exact commands), free-tier limits, and what happens if the database or host sleeps.
- `docs/CODEX_HANDOFF.md` and `docs/PLAN.md` (M6 status, live URL).

## Checks

All tests, build and lint, the integration suite, a headless click-through in both modes (local tracker unchanged; public mode without tracker routes, with the browser list), and a final check of the live site. Ask before every push and before anything touches a hosted service. Open PRs with `gh`; don't merge.
