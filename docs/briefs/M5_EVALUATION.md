# M5 brief — evaluation report: how good are the extractors, and what does the catalogue show?

Start Claude Code from the project root (after `/clear`), then say:
"Read docs/briefs/M5_EVALUATION.md and follow it. Plan first and wait for my approval."

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md, docs/PLAN.md, docs/EXTRACTION.md and docs/review/sprint1/ (README, SPOT_CHECK.md). Create `feat/evaluation` from an up-to-date `main`. This is the Data Scientist milestone. No catalogue facts change, no migrations, no new model calls unless I approve them.

## Goal

A short, honest report (`docs/EVALUATION.md`) that answers:

1. How close do the extractors (pattern rules, local Gemma `gemma4:e4b`) get to the reviewed catalogue values, field by field?
2. Did the v2 date guardrail help (v1 vs v2 on the same pages)?
3. How often does each extractor propose something unsupported, and how often does it correctly stay silent?
4. What does the catalogue itself show (funding types, Thai eligibility, deadline timing)?

An interviewer should understand the main result in 30 seconds, and the limits in another 30.

## 1. Data

- Extraction runs already stored in the local `extraction_runs` table (pattern and ollama, v1 and v2 runs on the snapshots). Use the latest successful run per snapshot, extractor and version.
- Reference values: the catalogue records as imported (assistant-checked for 17 records, 6 older records checked by me). Record for each record who checked it.
- My spot check (`SPOT_CHECK.md`): 5 records, 15 values, 1 wrong (DAAD Thai eligibility). Use it to estimate the reference's own error rate.
- Fields scored: `application_opens`, `application_deadline`, `funding_category`, `degree_levels`, `countries`, `intake_year`, `call_status`. Skip `deadline_note` (free text). Treat list fields as sets.

## 2. Metrics (per extractor, per version, per field, and overall)

For each field on each record with a snapshot:

| Case | Name |
| --- | --- |
| Extractor proposes a value, reference has the same value | correct |
| Extractor proposes a value, reference has a different value | wrong |
| Extractor proposes a value, reference is unknown | unsupported |
| Extractor proposes nothing, reference has a value | missed |
| Extractor proposes nothing, reference is unknown | correct silence |

Report:
- precision = correct / (correct + wrong + unsupported)
- coverage = correct / (correct + missed)
- correct-silence rate
- counts behind every percentage, so small numbers are visible

Also: rejected proposals per guardrail (quote not found, validation, date not stated) for v1 vs v2; average time per page; tokens for Gemma.

## 3. Catalogue landscape (small, descriptive)

- Funding categories, Thai eligibility (yes, no, unknown), degree levels, study destinations, and deadlines by month, for the 23 published records.
- One or two simple charts (bar charts), saved as PNG or SVG in `docs/evaluation/`, referenced from the report. Use matplotlib only if it installs cleanly; otherwise Markdown tables are enough.

## 4. Honesty section (required)

State clearly:
- The reference values were mostly filled by an AI assistant, not a human. So the main numbers measure **agreement with a stronger AI**, not accuracy. The spot check gives a rough error estimate for that reference (1 wrong of 15 checked values; n is tiny).
- The v2 date guardrail was designed after seeing the first 7 pages, so v2 results on those 7 are not an unseen test. Report the 11 later pages separately as the fairer check.
- About 17 records × 7 fields: small samples, wide uncertainty. No significance claims.
- Pages that could not be fetched (manual-only, failures) are excluded, which biases toward easier pages.
- The extractor hints were visible during review on some records (if the sheets say so).

## 5. Deliverables

- `backend/evaluation/run_eval.py` (or similar): reads the database read-only, computes everything, writes `docs/EVALUATION.md` and the charts. Rerunnable with one command. Unit tests for the scoring function (each of the five cases, list fields as sets, date formats).
- `docs/EVALUATION.md`: one-paragraph summary with the headline numbers, the tables, the charts, the honesty section, and "what I'd do next" (e.g. a human-verified answer key of 20 records, more pages with explicit dates, trying Gemini on the same inputs).
- A 5-line "In an interview" summary at the end of your report to me.

## Checks

All tests, build, lint. Show me the report draft (rendered numbers) before committing the final version. Ask before pushing; PR into `main`; don't merge.
