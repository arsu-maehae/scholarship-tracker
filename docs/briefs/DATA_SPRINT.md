# Data sprint brief — grow the catalogue to ~25 verified scholarships

> **Changed by the owner on 29 November.** Sheets are now filled by an AI assistant, not the owner; records are marked `checked_by = assistant` and say so to readers. This replaces the work split, "No fact is published from Claude Code's reading" and the M5 answer-key rule below. See `docs/review/sprint1/README.md`.

Start Claude Code from the project root (after `/clear`), then say:
"Read docs/briefs/DATA_SPRINT.md and follow it. Plan first and wait for my approval."

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md, docs/PLAN.md, docs/REVIEW_CHECKLIST.md, docs/PIPELINE.md and docs/EXTRACTION.md. Make sure PR #5 is merged and `feat/personal-scholarship-tracker` is up to date, then create branch `data/catalogue-sprint-1`. First commit: this brief, M4 marked Done in docs/PLAN.md, and a "Data sprint" row added before M5 (needs M4; delivers ~25 verified records; this brief; in progress).

## Goal

Grow the catalogue from 12 to about 25 published scholarships, with verified application dates wherever the official page states them. This also builds the answer key for M5. The work is split:

- **Claude Code**: finds candidate official pages, creates draft records with identity fields only, fetches pages through the pipeline, runs the extractors, and prepares a review sheet per record.
- **Me (owner)**: confirms each page is the real official source, checks every value on the page, and fills in the review sheet. Only values I confirmed are published.

No fact is published from Claude Code's reading of a page or from an extractor. Unknown stays unknown.

## Who the catalogue is for

A Thai applicant looking for postgraduate (mainly master's, some PhD) funding in AI, data science, software engineering, cybersecurity or robotics. Prefer scholarships open to Thai nationals with a current or upcoming round (2027 intake or later) whose official page states dates.

## 1. Candidates (Claude Code, then stop)

- Use web search to propose about 18 candidates (to end with ~13 good ones after my review). For each: scheme, programme/award name, the official page URL (the provider's own site, not an agent, blog or news), why it fits, and whether the page appears to state full dates for the next round.
- Starting ideas to check, not facts: more Erasmus Mundus master's programmes in AI, data science, cybersecurity or robotics; Stipendium Hungaricum; Taiwan ICDF; Türkiye Scholarships; New Zealand Manaaki; Swedish Institute; Chinese Government Scholarship; A*STAR SINGA; KAUST; Japanese university or JASSO programmes; Korean university scholarships; Thai government awards with published calls.
- Also look for a second official page for the existing records whose current page states no dates (e.g. a call or "how to apply" page), as `funding`/`faq`/`other` sources in `data/sources.json`. Check whether any existing record's round has moved on and needs a new `source_key` (new cycle = new key, per AGENTS.md).
- Show the list as a table and STOP. I approve, remove or replace candidates.

## 2. Draft records and fetching (after my approval)

- For approved candidates: add new schemes to `seed.py` if needed (preview, then run after my OK), and add records to a new data file (e.g. `backend/data/scholarships_sprint1.json`) with only `source_key`, `scheme_slug`, `title`, `cycle`, `official_url` and `"review_state": "draft"`. Drafts never appear in public search.
- Import preview → my approval → `--apply`. Then `pipeline.sources sync` (preview → apply), `pipeline.run` for the new sources, and `pipeline.report`.
- Run `extraction.run` with `pattern` and `ollama` (current guardrail version) on the new snapshots. I will make sure Ollama is running and games are closed.
- Sites that refuse or need JavaScript: report them; I decide whether to keep the record as manual-only. Never work around a refusal.

## 3. Review sheets (Claude Code prepares, I fill)

- Write one Markdown sheet per record in `docs/review/sprint1/<source_key>.md` (create the folder; use a filename-safe version of the key). Each sheet has: official URL(s); a table with every catalogue field (countries, degree_levels, fields_of_study, funding_category, funding_notes, intake_year, application_opens, application_deadline, deadline_note, call_status, description); each extractor's proposal and quote as hints; and an empty **Verified value** column plus "Checked on" and "My notes".
- Make it clear in the sheet that proposals are hints, not answers.
- Also add sheets for the 7 existing records that have snapshots (Chevening, MEXT, DAAD, Study in Korea, Study in NL, Fulbright, EDISS), so they get verified dates too.
- Commit the empty sheets, then STOP and tell me. I fill them in over time; I may come back across several sessions.

## 4. Publishing (each time I say a batch of sheets is done)

- Read only the **Verified value** column and "Checked on" from the sheets I name. Blank verified value = unknown (omit or null as the importer rules say). Never fill a blank from a proposal.
- Update the data files: values, `last_checked` = my "Checked on" date, and `review_state: published` only if I wrote "publish" in the sheet and the record has `official_url` and `last_checked`.
- Import preview → show me the exact changes per record → my approval → `--apply`. Re-check that `source_changed_at` flags behave as designed.
- Mark each sheet "Imported on <date>".

## 5. M5 readiness

- Keep a small table in `docs/review/sprint1/README.md`: record, has snapshot, sheet filled, dates verified (yes/no/not stated), published. M5 can start when about 15–20 records have a filled sheet and a snapshot.
- The M5 evaluation uses only my verified values as the answer key. Note in the README that the extractor hints were visible while I verified (a possible bias M5 must mention).

## 6. Docs and finish

- `docs/CODEX_HANDOFF.md`: dated note for each batch.
- Checks each time data changes: importer tests, import preview (only the expected changes), `alembic check`, pipeline report.
- Push and open a PR into `feat/personal-scholarship-tracker` when I say the sprint is done (or a batch is worth merging); wait for CI; don't merge.
