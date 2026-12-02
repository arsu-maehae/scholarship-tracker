# Scholarship Tracker — v1.0 plan (v2)

Goal date: v1.0 finished Saturday 5 December 2026. Revised 28 November 2026 after the Day 0 cleanup; planned by milestones instead of fixed days from 29 November.
This plan is the roadmap to v1.0. `docs/SCHOLARSHIP_TRACKER_BUILD_PLAN.md` is kept for history.

## Product shape

One app with two parts:

- **Private tracker (local only).** The existing PostgreSQL tracker on `feat/personal-scholarship-tracker`: applications, official and personal deadlines, tasks, notes, archive. It holds personal data, keeps its local-only write guard and is never deployed publicly.
- **Public catalogue.** Scholarship search over verified official facts, kept fresh by a fetch pipeline and AI-drafted updates that a human reviews. Only public facts, so it is safe to deploy.
- **Link:** "Add to my tracker" on a catalogue scholarship creates a tracker application pre-filled from the catalogue (local app only).

```
Official pages → fetch + snapshot (DE) → pattern / Gemma (Gemini optional) drafts with evidence (AI)
→ importer validation + human review (SE) → public catalogue search (SE) ──→ "Add to my tracker" (private, local)
                                  ↘ evaluation: pattern baseline vs local Gemma (DS)
```

## Rules

- Extractor output is always a draft. Facts come only from official sources.
- Owner decision, 29 November: an AI assistant may check facts on official pages. The owner approves every import; those records are marked `checked_by = assistant`, and readers are told to confirm before applying.
- Zero spending: Gemini free tier or local Ollama; free hosting tiers only.
- Only public official pages are ever sent to an AI provider, never personal tracker data.
- One migration chain. New migrations follow the current head (`e1b5c9d3a7f4` with data sprint 2). Never copy `models.py` from the restart worktree (it lacks this branch's columns; autogenerate would drop them).
- Base branch: `feat/personal-scholarship-tracker`. Each milestone: a branch from it, a PR back into it, merged by the owner after CI passes. `main` is updated in M6, before the scheduled cron is enabled; any last fixes are merged in M7.

## AI providers (M4–M5)

The comparison is a non-AI **pattern baseline** against **local Gemma**, with Gemini as an optional third extractor (owner decision, 29 November). `docs/EXTRACTION.md` has the details.

- `pattern` — rules; reuses the restart worktree's date patterns.
- `ollama` — local Gemma, `OLLAMA_MODEL=gemma4:e4b` (`gemma4:e2b` only if `e4b` is missing), `OLLAMA_HOST=http://localhost:11434`. Verified at 100% GPU on the owner's RTX 4060 (close games first).
- `gemini` (optional) — free tier, cloud. Runs only when `GEMINI_API_KEY` and `GEMINI_FREE_TIER_CONFIRMED=true` are set.

`LLM_PROVIDER` sets the default extractor.

Models return structured JSON (ISO dates, enum values). Evidence quotes are stored beside the record, not inside it, because `validate_document()` rejects unknown properties. Every quote must appear in the saved snapshot text. The deployed backend never calls Ollama; extraction runs locally.

## Definition of done (v1.0)

- [ ] Public URL for the catalogue; at least 25 checked scholarships (owner or labelled assistant check) with deadlines (or explicit unknowns).
- [ ] Every published fact links to an official source with a `last_checked` date.
- [ ] Private tracker works locally, including "Add to my tracker" from the catalogue.
- [ ] Official pages are fetched on a schedule; content changes mark catalogue records as changed since their last check (they stay published).
- [ ] Drafts with evidence quotes from the pattern and Gemma extractors (Gemini optional); human approves before publishing.
- [ ] `docs/EVALUATION.md` reports how far the pattern baseline and local Gemma agree with the AI-assistant labels, and reports owner-checked values separately (Gemini too if it was configured).
- [ ] CI passes: importer, integration, pipeline and extraction tests, frontend build.
- [ ] README explains product, architecture, decisions and results per role.

## Milestones

Goal date: **Saturday 5 December 2026**. A milestone starts when what it needs is ready, not on a set day.

| Milestone | Needs first | Brief | Status |
| --- | --- | --- | --- |
| M1 Catalogue search, deadlines, add to tracker | — | `docs/briefs/DAY1_DEADLINES.md` | Done |
| M2 Detail page, keyword search, API tests, tracker fixes | M1 | `docs/briefs/DAY2_DETAIL_SEARCH.md` | Done |
| M3 Source pipeline | M2 | `docs/briefs/DAY3_SOURCE_PIPELINE.md` | Done |
| M4 AI extraction | M3 | `docs/briefs/M4_AI_EXTRACTION.md` | Done |
| Data sprint | M4 | `docs/briefs/DATA_SPRINT.md` | Imported 17 assistant-checked records; Global Korea skipped by the owner (unchanged) |
| U1 Applicant features | Data sprint part 1 | `docs/briefs/U1_APPLICANT_FEATURES.md` | Done |
| M5 Evaluation | M4 and about 15–20 verified records | `docs/briefs/M5_EVALUATION.md` | Done: `docs/EVALUATION.md`, approved by the owner on 2 December |
| M6 Deploy, merge to `main`, scheduled runs | M3 | `docs/briefs/M6_DEPLOY.md` | Done. Live: https://scholarship-tracker-m2mx.vercel.app. First successful scheduled page check on 2 December |
| M7 README, demo, release | M1–M6 | Not written yet | README written (2 December); demo, CV bullets and release not started |

What each one delivers:

- **M1:** catalogue search restored from `main`, catalogue deadline fields, "Add to my tracker". Done when search, deadlines and add-to-tracker work locally and tests pass.
- **M2:** catalogue detail page, text search `q`, API tests, tracker fixes. Done when find → open → add to tracker works.
- **M3:** safe fetcher, `catalogue_sources` and `source_snapshots`, change detection → `source_changed_at` and a public notice (not `needs_review`, which would hide the record), manual-only sources, local commands (`docs/PIPELINE.md`). Done when a run stores snapshots and flags changes.
- **M4:** extraction providers (pattern baseline, Ollama, optional Gemini) reading the stored snapshot text (`pipeline/text.py`, written instead of `html_blocks()`), evidence stored separately, quote check, drafts through importer preview. Done when a snapshot becomes a reviewed draft with evidence.
- **Data sprint:** about 25 published records checked on official pages, with application dates wherever a page states them. From 29 November the sheets are filled by an AI assistant and spot-checked by the owner. Done when about 15–20 records have a filled review sheet and a snapshot, and the values are imported.
- **U1:** Thai eligibility and English requirement fields, a Thai nationals filter, and "Add to calendar" for confirmed deadlines. Done when merged with CI passing; values arrive with data sprint part 2.
- **M5:** per-field agreement of the pattern baseline and local Gemma (optionally Gemini) with the AI-assistant labels (not accuracy: no human-verified answer key; owner-checked values reported separately), landscape charts, `docs/EVALUATION.md`. Compare `v1-title-scheme` with `v2-date-support`, stating that the date check was added after seeing the first run on the same 7 pages, so v2 is not tested on unseen data (`docs/EXTRACTION.md`). Done when the evaluation report is committed.
- **M6:** deploy the catalogue only (Vercel and Neon free tiers; Render asked for a card), tracker routes disabled in production by config, a browser-only saved list for visitors; after CI passes, merge `feat/personal-scholarship-tracker` into `main`, which enables the daily GitHub Actions check against Neon (scheduled workflows run only from the default branch). `docs/DEPLOY.md` has the steps. Backup scripts are not part of the M6 brief; the online catalogue can be rebuilt from the repository. Done when the public link works and a scheduled run succeeds.
- **M7:** README, diagram, demo video, CV bullets, final merge into `main`, `v1.0.0` release tag. Done when every item in the definition of done is ticked.

## Ongoing: verify scholarships (owner)

Runs alongside every milestone, from official sources, with a `last_checked` date for each record.

- 23 published records after the 29 November import: 17 assistant-checked, 6 earlier ones; 11 have a deadline.
- M5 needs about 15–20 verified records; v1.0 needs at least 25.
- Check manual-only and failing sources by hand (`python -m pipeline.report` lists them).

## Cut from v1.0

Restart worktree's tracker, checker and student profile, and its migrations 3a–8a; public tracker or accounts; email reminders; admin review page (review uses importer preview); frontend test suite beyond what exists.

## Workflow

- Claude Code (local) implements each milestone's brief on a branch, runs checks, opens a PR into `feat/personal-scholarship-tracker`.
- The owner tests in the browser, verifies data from official sources, and merges after CI passes.
- The planning chat writes briefs, reviews PRs and explains changes for interviews.
