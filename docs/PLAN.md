# Scholarship Tracker — v1.0 plan (v2)

Goal date: v1.0 finished Saturday 5 December 2026. Revised 28 November 2026 after the Day 0 cleanup; planned by milestones instead of fixed days from 29 November.
This plan is the roadmap to v1.0. `docs/SCHOLARSHIP_TRACKER_BUILD_PLAN.md` is kept for history.

## Product shape

One app with two parts:

- **Private tracker (local only).** The existing PostgreSQL tracker on `feat/personal-scholarship-tracker`: applications, official and personal deadlines, tasks, notes, archive. It holds personal data, keeps its local-only write guard and is never deployed publicly.
- **Public catalogue.** Scholarship search over verified official facts, kept fresh by a fetch pipeline and AI-drafted updates that a human reviews. Only public facts, so it is safe to deploy.
- **Link:** "Add to my tracker" on a catalogue scholarship creates a tracker application pre-filled from the catalogue (local app only).

```
Official pages → fetch + snapshot (DE) → pattern / Gemini / Gemma drafts with evidence (AI)
→ importer validation + human review (SE) → public catalogue search (SE) ──→ "Add to my tracker" (private, local)
                                  ↘ evaluation: baseline vs Gemini vs Gemma (DS)
```

## Rules

- AI output is always a draft. Only a human publishes facts, only from official sources.
- Zero spending: Gemini free tier or local Ollama; free hosting tiers only.
- Only public official pages are ever sent to an AI provider, never personal tracker data.
- One migration chain. New migrations follow the current head (`b7e4c1a9d2f3` with M3). Never copy `models.py` from the restart worktree (it lacks this branch's columns; autogenerate would drop them).
- Base branch: `feat/personal-scholarship-tracker`. Each milestone: a branch from it, a PR back into it, merged by the owner after CI passes. `main` is updated in M6, before the scheduled cron is enabled; any last fixes are merged in M7.

## AI providers (M4–M5)

Chosen by `.env`:

- `LLM_PROVIDER=gemini` — free tier, cloud.
- `LLM_PROVIDER=ollama` — local Gemma, `OLLAMA_MODEL=gemma4:e4b` (fallback `gemma4:e2b`), `OLLAMA_HOST=http://localhost:11434`. Verified at 100% GPU on the owner's RTX 4060 (close games first).
- A third, non-AI **pattern baseline** reuses the restart worktree's extraction patterns for comparison.

Models return structured JSON (ISO dates, enum values). Evidence quotes are stored beside the record, not inside it, because `validate_document()` rejects unknown properties. Every quote must appear in the saved snapshot text. The deployed backend never calls Ollama; extraction runs locally.

## Definition of done (v1.0)

- [ ] Public URL for the catalogue; at least 25 verified scholarships with deadlines (or explicit unknowns).
- [ ] Every published fact links to an official source with a `last_checked` date.
- [ ] Private tracker works locally, including "Add to my tracker" from the catalogue.
- [ ] Official pages are fetched on a schedule; content changes mark catalogue records as changed since their last check (they stay published).
- [ ] Drafts with evidence quotes from pattern, Gemini and Gemma extractors; human approves before publishing.
- [ ] `docs/EVALUATION.md` compares the three extractors against verified records.
- [ ] CI passes: importer, integration, pipeline and extraction tests, frontend build.
- [ ] README explains product, architecture, decisions and results per role.

## Milestones

Goal date: **Saturday 5 December 2026**. A milestone starts when what it needs is ready, not on a set day.

| Milestone | Needs first | Brief | Status |
| --- | --- | --- | --- |
| M1 Catalogue search, deadlines, add to tracker | — | `docs/briefs/DAY1_DEADLINES.md` | Done |
| M2 Detail page, keyword search, API tests, tracker fixes | M1 | `docs/briefs/DAY2_DETAIL_SEARCH.md` | Done |
| M3 Source pipeline | M2 | `docs/briefs/DAY3_SOURCE_PIPELINE.md` | Built on `feat/source-pipeline`; not merged |
| M4 AI extraction | M3 | Not written yet | Not started |
| M5 Evaluation | M4 and about 15–20 verified records | Not written yet | Not started |
| M6 Deploy, merge to `main`, scheduled runs | M3 | Not written yet | Not started |
| M7 README, demo, release | M1–M6 | Not written yet | Not started |

What each one delivers:

- **M1:** catalogue search restored from `main`, catalogue deadline fields, "Add to my tracker". Done when search, deadlines and add-to-tracker work locally and tests pass.
- **M2:** catalogue detail page, text search `q`, API tests, tracker fixes. Done when find → open → add to tracker works.
- **M3:** safe fetcher, `catalogue_sources` and `source_snapshots`, change detection → `source_changed_at` and a public notice (not `needs_review`, which would hide the record), manual-only sources, local commands (`docs/PIPELINE.md`). Done when a run stores snapshots and flags changes.
- **M4:** extraction providers (pattern baseline, Gemini, Ollama) reading the stored snapshot text (`pipeline/text.py`, written instead of `html_blocks()`), evidence stored separately, quote check, drafts through importer preview. Done when a snapshot becomes a reviewed draft with evidence.
- **M5:** per-field accuracy of baseline vs Gemini vs Gemma on verified records, landscape charts, `docs/EVALUATION.md`. Done when the evaluation report is committed.
- **M6:** deploy the catalogue only (Vercel, Render and Neon free tiers), tracker routes disabled in production by config; after CI passes, merge `feat/personal-scholarship-tracker` into `main`, THEN enable the GitHub Actions cron against Neon (scheduled workflows run only from the default branch); adapt backup scripts. Done when the public link works and a scheduled run succeeds.
- **M7:** README, diagram, demo video, CV bullets, final merge into `main`, `v1.0.0` release tag. Done when every item in the definition of done is ticked.

## Ongoing: verify scholarships (owner)

Runs alongside every milestone, from official sources, with a `last_checked` date for each record.

- 12 published records on 29 November, none with a deadline recorded.
- M5 needs about 15–20 verified records; v1.0 needs at least 25.
- Check manual-only and failing sources by hand (`python -m pipeline.report` lists them).

## Cut from v1.0

Restart worktree's tracker, checker and student profile, and its migrations 3a–8a; public tracker or accounts; email reminders; admin review page (review uses importer preview); frontend test suite beyond what exists.

## Workflow

- Claude Code (local) implements each milestone's brief on a branch, runs checks, opens a PR into `feat/personal-scholarship-tracker`.
- The owner tests in the browser, verifies data from official sources, and merges after CI passes.
- The planning chat writes briefs, reviews PRs and explains changes for interviews.
