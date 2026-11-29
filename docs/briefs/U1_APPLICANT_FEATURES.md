# U1 brief — applicant features: Thai eligibility, English requirement, Add to calendar

Start Claude Code from the project root (after `/clear`), then say:
"Read docs/briefs/U1_APPLICANT_FEATURES.md and follow it. Plan first and wait for my approval."

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md and docs/PLAN.md.

## 0. Branch setup

The data sprint branch `data/catalogue-sprint-1` holds the drafts, sources and 26 empty review sheets, but no catalogue facts yet. Before U1:

1. Push `data/catalogue-sprint-1`, open a PR into `feat/personal-scholarship-tracker` titled "Data sprint part 1: drafts, sources and review sheets", wait for CI and report. I merge it.
2. After I confirm the merge, update `feat/personal-scholarship-tracker` and create `feat/applicant-fields` from it. Imports of my filled sheets happen later on a new branch (`data/catalogue-sprint-2`), after U1 is merged, so the new fields can be imported too.

Stop and tell me if there are local changes other than this brief.

## Goal

Make the catalogue answer the questions real applicants ask. Focus: "Help Thai students find and track funded master's and PhD places in AI, data, cybersecurity and robotics, with every fact checked against the official page."

Rules as before: one migration chain (current head `c9a1f4e7b2d8`), show me the migration and back up before touching my real database, no invented facts (existing records start as unknown for the new fields), tracker untouched.

## 1. New catalogue fields (migration after `c9a1f4e7b2d8`)

- `scholarships.open_to_thai` BOOLEAN NULL (null = not stated or not yet checked).
- `scholarships.eligibility_note` TEXT NULL (what the page says about who can apply, short).
- `scholarships.english_requirement` TEXT NULL (as stated, e.g. "IELTS 6.5, no band below 6.0").
- Hand-written, named, tested up/down/up on a throwaway database.

## 2. Importer

- Accept the three optional fields with the usual rules: omission preserves, explicit null clears, text limits (eligibility_note 2000, english_requirement 500), boolean type checked strictly.
- Tests for valid, invalid type, preserve and clear.
- Update `docs/REVIEW_CHECKLIST.md` with how to record them (`open_to_thai` true only if the page clearly includes Thai nationals or all nationalities; false only if it clearly excludes them).

## 3. Catalogue API

- List and detail return the three fields.
- New filter `open_to_thai` (bool). With `true`: only records with `open_to_thai = true`, unless `include_unstated_eligibility=true`, which also returns null ones marked as unverified (like the existing "possible matches" pattern for fields). Records with `false` never appear when the filter is on.
- Items get `eligibility_match`: `confirmed` / `unverified` / `not_filtered`.
- API tests in the PostgreSQL suite.

## 4. Add to calendar

- `GET /api/scholarships/{id}/deadline.ics`: published records only (same 404 as detail), and only when `application_deadline` is set (otherwise 404 "No confirmed deadline").
- One all-day event on the deadline date (all-day avoids pretending to know a time zone), summary "Deadline: <title>", description with the deadline note, the official URL and "Confirm the deadline on the official website before relying on it", a stable UID, correct RFC 5545 escaping and line folding, `Content-Type: text/calendar; charset=utf-8`, filename via `Content-Disposition`.
- Tests: valid structure, escaping of commas/semicolons/newlines, 404 cases.
- Frontend: "Add to calendar" link on cards and the detail page, shown only when a deadline is confirmed. Optionally also a Google Calendar link built from the same data (all-day, no tracking parameters).

## 5. Catalogue UI

- Filter panel: "Open to Thai nationals" checkbox plus "Include scholarships where this isn't stated yet" (enabled only when the first is checked; same draft → "Find scholarships" pattern and Reset).
- Card: a small label "Open to Thai applicants" when true; "Thai eligibility not confirmed" when null and the filter is on with unstated included.
- Detail page: an "Eligibility" section with the eligibility note and English requirement ("Not recorded" when empty).
- Header/intro text updated to the focus statement, in plain English.
- Build, lint and a headless click-through with fake data, as before.

## 6. Docs

- `docs/CODEX_HANDOFF.md` milestone note; `docs/PLAN.md` U1 status.

## Finish

Focused commits; all checks (Alembic, importer, pipeline, extraction, integration/API tests, import preview with only UNCHANGED records, build, lint). Show the diff stat, explain in plain English for an interview, ask before pushing, then open a PR into `feat/personal-scholarship-tracker`, wait for CI, report. Don't merge.
