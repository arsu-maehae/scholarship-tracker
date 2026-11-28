# Scholarship Tracker — v1.0 week plan (v2)

Target: v1.0 finished Saturday 5 December 2026. Revised 28 November 2026 after the Day 0 cleanup.
This plan is the roadmap for this week. `docs/SCHOLARSHIP_TRACKER_BUILD_PLAN.md` is kept for history.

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
- One migration chain. New migrations follow the current head (`2a0b2c3d4e5f` today). Never copy `models.py` from the restart worktree (it lacks this branch's columns; autogenerate would drop them).
- Base branch for this week: `feat/personal-scholarship-tracker`. Each day: a branch from it, a PR back into it, merged by the owner after CI passes. `main` is updated on Day 6, before the scheduled cron is enabled; any last fixes are merged on Day 7.

## AI providers (Day 4–5)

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

## Daily plan

| Day | Build | Data work (owner) | Done when |
| --- | --- | --- | --- |
| Sun 29 Nov | Day 1 — restore catalogue search from `main` onto this branch; catalogue deadline fields (migration after `2a0b2c3d4e5f`); "Add to my tracker" | Verify 5 new records | Search, deadlines and add-to-tracker work locally; tests pass |
| Mon 30 Nov | Day 2 — catalogue detail page, text search `q`, API tests; tracker fixes (unsaved-edit warning, blank-cycle duplicate test) | Verify 5 more (15 total) | Find → open → add to tracker works |
| Tue 1 Dec | Day 3 — port `official_page.py` + fetch tests from restart; `catalogue_sources` + `source_snapshots` tables; hash change detection → `source_changed_at` and a public notice (not `needs_review`, which would hide the record); local run command (cron enabled on Day 6) | Source URLs for all records | A run stores snapshots and flags changes |
| Wed 2 Dec | Day 4 — extraction providers (pattern baseline, Gemini, Ollama), `html_blocks()` text prep, evidence stored separately, quote check, drafts go through importer preview | Verify 5 more (20 total) | A snapshot becomes a reviewed draft with evidence |
| Thu 3 Dec | Day 5 — evaluation: per-field accuracy of baseline vs Gemini vs Gemma on verified records; landscape charts; `docs/EVALUATION.md` | Verify 5 more (25 total) | Evaluation report committed |
| Fri 4 Dec | Day 6 — deploy catalogue only (Vercel + Render + Neon free tiers); tracker routes disabled in production by config; after CI passes, merge `feat/personal-scholarship-tracker` into `main`, THEN enable the GitHub Actions cron against Neon (scheduled workflows only run from the default branch); adapt backup scripts | Check live site | Public link works; scheduled run succeeds |
| Sat 5 Dec | Day 7 — README, diagram, demo video, CV bullets; final merge of any last fixes into `main`; `v1.0.0` release tag | — | Every done item ticked |

## Cut from the week

Restart worktree's tracker, checker and student profile, and its migrations 3a–8a; public tracker or accounts; email reminders; admin review page (review uses importer preview); frontend test suite beyond what exists.

## Workflow

- Claude Code (local) implements each day's brief on a branch, runs checks, opens a PR into `feat/personal-scholarship-tracker`.
- The owner tests in the browser, verifies data from official sources, and merges after CI passes.
- The planning chat writes briefs, reviews PRs and explains changes for interviews.
