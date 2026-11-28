# Scholarship Tracker — v1.0 week plan

Target: v1.0 finished Saturday 5 December 2026. Prepared 28 November 2026.

The project must demonstrate Software Engineer, Data Engineer, AI Engineer and Data Scientist skills through one product:

```
Official websites → fetch + snapshot (DE) → LLM draft with evidence (AI)
→ validate + human review (SE) → search API + React app + tracker (SE)
                                   ↘ evaluation + analytics (DS)
```

AI output is always a draft. Only a human publishes facts, and only from official sources.

## Definition of done (v1.0)

- [ ] Public URL; at least 25 verified scholarships with deadlines (or explicit unknowns).
- [ ] Every published fact links to an official source with a `last_checked` date.
- [ ] Users can save scholarships and track application status.
- [ ] Official pages are fetched on a schedule; content changes flag records `needs_review`.
- [ ] An LLM drafts records with evidence quotes; a human approves before publishing.
- [ ] `docs/EVALUATION.md` measures extraction accuracy against verified records.
- [ ] CI passes: importer, integration, pipeline tests and frontend build.
- [ ] README explains product, architecture, decisions and results per role.

## Daily plan

| Day | Build | Data work (owner) | Done when |
| --- | --- | --- | --- |
| Sun 29 Nov | Day 1 — application deadline fields: migration, importer, API filters/sort, UI | `docs/REVIEW_CHECKLIST.md`; verify 5 new records | Deadlines show in the app; tests pass |
| Mon 30 Nov | Day 2 — detail endpoint/page, text search (`q`), localStorage tracker, API tests | Verify 5 more (15 total) | Find → open → save → track works |
| Tue 1 Dec | Day 3 — `sources` + `source_snapshots` tables, generic fetcher, hash change detection, daily GitHub Actions cron | Source URLs for all records | A run stores snapshots and flags changes |
| Wed 2 Dec | Day 4 — LLM extraction with two providers (Gemini or local Ollama, see AI providers) to structured draft JSON with an evidence quote per field, quote check, `validate_document()` guardrail | Verify 5 more (20 total) | A new URL becomes a reviewed draft |
| Thu 3 Dec | Day 5 — evaluation notebook (per-field accuracy, 2 prompts), landscape charts, `docs/EVALUATION.md` | Verify 5 more (25 total) | Evaluation report committed |
| Fri 4 Dec | Day 6 — deploy (Vercel + Render + Neon), CORS/production config; NL search if time | Check live site | Public link works |
| Sat 5 Dec | Day 7 — README, architecture diagram, demo video, CV bullets, `v1.0.0` release | — | Every done item ticked |

## AI providers

Extraction supports two providers, chosen in `.env`:

- `LLM_PROVIDER=gemini`: cloud, free tier.
- `LLM_PROVIDER=ollama`: local Gemma on the owner's PC through Ollama at `http://localhost:11434`. Model `gemma4:e4b`, fallback `gemma4:e2b`. The owner has verified that both run at 100% GPU on an RTX 4060.

Rules for both providers:

- The model returns structured JSON (ISO dates, enum values) that passes `validate_document()`, with an evidence quote per field.
- Only public official pages are ever sent to an AI provider, never personal tracker data.

The Day 5 evaluation compares both providers on the verified records.

## Cut from the week (after v1.0)

Admin review page (review uses importer preview), user accounts, email reminders, per-source fetchers, Prefect orchestration, frontend test suite, more than 25 records.

## Workflow

- Claude Code (local) implements each day's brief on a feature branch, runs checks, opens a PR.
- The owner tests the feature in the browser, verifies data from official sources, and merges after CI passes.
- The planning chat writes briefs, reviews PRs and explains changes for interviews.
