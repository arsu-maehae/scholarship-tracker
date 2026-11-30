# Day 3 brief — official source pipeline (fetch, snapshot, change detection)

Start Claude Code from the project root (after `/clear`), then say:
"Read docs/briefs/DAY3_SOURCE_PIPELINE.md and follow it. Plan first and wait for my approval."

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md and docs/PLAN.md. Make sure PR #3 is merged and `feat/personal-scholarship-tracker` is up to date with origin, then create branch `feat/source-pipeline` from it. Stop and tell me if there are local changes.

## Goal

The catalogue keeps itself honest: a command fetches each scholarship's official pages politely and safely, stores a text snapshot with a content hash, and flags a record when its official page changed after our last check. This is the Data Engineer part of the project, and the input for Day 4's AI extraction.

Rules as before: one migration chain (head `470702a0dda2`), show me the migration and back up before touching my real database, no invented facts, tracker untouched. Do not modify the restart worktree; copy from it.

## 1. Safe fetcher (port from the restart worktree, caec967)

- Bring over `official_page.py` and its fetch tests into a new `backend/pipeline/` package. Drop the EMMIR presets and anything the pipeline doesn't use.
- Keep its protections: HTTPS only, public addresses only (block localhost, private, link-local and metadata ranges, also after redirects), redirect limit, size and time limits.
- Check the IPv6-first concern you raised: make sure it falls back to another address and works on GitHub's runners.
- Add politeness: obey robots.txt (standard library `urllib.robotparser`, cached per host), send a User-Agent that names the project and links to the GitHub repo, and wait at least a few seconds between requests to the same host.
- HTML only for now. A PDF or other type is recorded as "unsupported content type", not parsed.

## 2. Text normalisation

- Port `html_blocks()` from the restart worktree's `extraction.py` to turn HTML into clean visible text (no scripts, styles, navigation noise). Check it doesn't drop real content such as tables and list items; fix and test if it does.
- The content hash (SHA-256) is computed on the normalised text, so whitespace, script or tracking changes don't count as page changes.

## 3. Tables (migration after `470702a0dda2`, hand-written, tested on a throwaway database)

- `catalogue_sources`: id, scholarship_id (FK, cascade delete), url, kind (`primary`, `funding`, `faq`, `other`), active, created_at; unique (scholarship_id, url).
- `source_snapshots`: id, source_id (FK, cascade delete), fetched_at, http_status, final_url, content_type, content_hash, text (normalised, capped length), error; index on (source_id, fetched_at).
- `scholarships.source_changed_at` TIMESTAMPTZ NULL.

Design decision (please keep): a detected change does NOT set `review_state` to `needs_review`, because that would hide a published scholarship from search whenever its page is edited. Instead `source_changed_at` is set, and the public card shows "Official page changed after our last check — confirm details on the official website". The importer clears `source_changed_at` when a newer `last_checked` is applied (add tests for that).

## 4. Commands (run from `backend`)

- `python -m pipeline.sources sync` — creates a `primary` source from each catalogue record's `official_url`; extra sources come from a small reviewed file `data/sources.json` (scholarship `source_key`, url, kind), validated like the importer (HTTPS, known keys, no duplicates). Preview by default, `--apply` writes.
- `python -m pipeline.run` — fetches active sources (`--source-id`, `--limit`, `--dry-run` options), stores a snapshot for every attempt, including failures, and sets `source_changed_at` when the hash differs from the previous successful snapshot taken after the record's `last_checked`. The first snapshot of a source is a baseline, not a change.
- `python -m pipeline.report` — prints a data-quality report: failing or dead sources (consecutive failures), records changed since check, records unchecked for 90+ days, published records without a deadline. Exit code 0 always; this is a report, not a gate.

## 5. API and UI

- Catalogue list and detail responses add `source_changed_since_check` (true when `source_changed_at` is set).
- Card and detail page show the notice above when true. No other UI changes.
- Small fix: the "Scholarships" results heading is focused by code on Next/Previous; hide its focus box the same way as the detail title, if it shows one.

## 6. Tests (no network in tests or CI)

- Saved HTML fixtures and a fake HTTP layer: normalisation, hash stability, change vs no change, first snapshot as baseline, failure snapshot, robots.txt disallow, blocked private addresses and redirects to them, unsupported content type, sources file validation, importer clearing `source_changed_at`.
- Add any new test files to CI.

## 7. Real run (with my approval)

After the migration is applied to my real database (backup first), run `sources sync` (preview, then `--apply` after I approve), then one `pipeline.run` against the real official pages, then `pipeline.report`. Show me the counts and any failures. These are read-only, polite requests to public pages.

## 8. Docs

- `docs/CODEX_HANDOFF.md`: dated milestone note (tables, commands, decision about `source_changed_at`, new head).
- A short `docs/PIPELINE.md`: what each command does, safety rules, how to add a source, how scheduling will work on Day 6.

## Checks to run and report

Alembic upgrade (after approval and backup), heads, check; importer tests; integration/API tests; new pipeline tests; import preview (only UNCHANGED); build and lint. Report what ran.

## Finish

Focused commits. Show `git diff --stat feat/personal-scholarship-tracker`, explain the change in plain English for an interview, and ask me before pushing. After approval: push, open a PR into `feat/personal-scholarship-tracker` with `gh`, wait for CI, report. Don't merge.
