# Day 2 brief — scholarship detail page, keyword search, API tests, tracker fixes

Start Claude Code from the project root (after `/clear`), then say:
"Read docs/briefs/DAY2_DETAIL_SEARCH.md and follow it. Plan first and wait for my approval."

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md and docs/PLAN.md. Make sure PR #2 is merged and `feat/personal-scholarship-tracker` is up to date with origin, then create branch `feat/catalogue-detail-search` from it. Stop and tell me if there are local changes (except the known no-content `backend/main.py` entry).

## Goal

A visitor can search the catalogue by keyword, open one scholarship to see everything we know about it, share a link to it, and add it to the tracker from there. Plus small tracker fixes from the Day 0 and Day 1 reviews.

Same rules as Day 1: no invented facts or dates, tracker guard unchanged, one migration chain (head is `470702a0dda2`), show me any migration and back up before touching my real database.

## 1. Detail endpoint (`backend/catalogue.py`)

- `GET /api/scholarships/{id}`: published records only; anything else (draft, needs_review, archived, missing) returns 404 with the same message, so hidden records cannot be discovered.
- Returns every list field plus `description` (the list endpoint keeps leaving it out).

## 2. Keyword search `q`

- New optional `q` on `GET /api/scholarships` (1–200 characters, trimmed; blank → 422). AND with all other filters.
- PostgreSQL full-text search over title, description and funding notes, English configuration, using `websearch_to_tsquery` so normal typing works (quotes, `-word`).
- Migration after `470702a0dda2`: a GIN expression index for that tsvector. Hand-written, named, upgrade/downgrade tested on a throwaway database like Day 1.
- Ordering: with `q` and `sort=relevance`, best text match first (`ts_rank`), then exact field match, then id. `sort=deadline` keeps its Day 1 order.
- Scheme names are not in the scholarships table; if a keyword like "Chevening" should match, include the scheme name through the join rather than copying data. Explain the choice.

## 3. API tests with FastAPI TestClient

- Add `httpx` to requirements (TestClient needs it).
- In the PostgreSQL integration suite (temporary database only), call the real HTTP routes: combined filters, `q` matching and ranking, `q` + filters, detail 200 for published and 404 for draft/missing, 422 for bad parameters, and one tracker read to prove the routers coexist.
- Keep the existing tests passing. Add the new test command to CI if it is a new file.

## 4. Frontend

- Keyword box at the top of the filter panel, using the same draft → "Find scholarships" pattern and Reset.
- Clicking a card title or a "View details" button opens a detail view inside "Find scholarships": full description, funding notes, dates and deadline note, destinations, degrees, fields, call status, official link, last checked, and "Add to my tracker".
- Use the URL hash (for example `#/scholarships/12`) so the detail view can be bookmarked or shared and the browser Back button returns to the results with filters and page kept. No router library.
- Missing or hidden record → "This scholarship is not in the public catalogue", with a link back.

## 5. Tracker fixes

- "Back to applications" asks before discarding unsaved edits (reuse the existing `comparable()` check).
- Use one definition of "today" in the tracker: the Bangkok date from `catalogueData.ts` (`bangkokToday`).
- Remove the BOM at the start of `frontend/src/Tracker.tsx`.
- Backend test for the duplicate check with a blank cycle (two applications, same URL, no cycle → 409; archiving still works for the existing one).
- If quick and safe: after saving while a status filter is active, the open application should stay visible with its tasks panel. If not quick, note it for later.

## 6. Docs

- `docs/CODEX_HANDOFF.md`: dated milestone note (detail endpoint, `q`, new head, API tests, tracker fixes).

## Checks to run and report

From `backend`: `alembic upgrade head` (after my approval and a backup), `alembic heads`, `alembic check`, importer tests, import preview of all data files (only UNCHANGED), the PostgreSQL integration and API tests on a temporary database. From `frontend`: `npm run build` and `npm run lint`. A headless click-through with fake data like Day 1, if you can.

## Finish

Focused commits. Show `git diff --stat feat/personal-scholarship-tracker`, explain the change in plain English for an interview, and ask me before pushing. After approval: push, open a PR into `feat/personal-scholarship-tracker` with `gh`, don't merge.
