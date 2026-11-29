# M4 brief — AI extraction with evidence (pattern baseline, Gemini, local Gemma)

Start Claude Code from the project root (after `/clear`), then say:
"Read docs/PLAN.md, find the next unfinished milestone, and follow its brief in docs/briefs/. Plan first and wait for my approval."

---

Read CLAUDE.md, AGENTS.md, docs/CODEX_HANDOFF.md, docs/PLAN.md and docs/PIPELINE.md. Make sure PR #4 is merged and `feat/personal-scholarship-tracker` is up to date, then create branch `feat/ai-extraction`. Mark M3 as Done in docs/PLAN.md as the first commit (with this brief). Stop and tell me if there are other local changes.

## Goal

Turn each saved official-page snapshot into a proposed catalogue update, where every proposed value carries an exact quote from the page as evidence. Three extractors produce proposals the same way, so M5 can compare them fairly:

- `pattern`: rule-based, no AI (adapted from the restart worktree's `extraction.py`).
- `gemini`: Google Gemini free tier, cloud.
- `ollama`: local Gemma on my PC (`gemma4:e4b`, fallback `gemma4:e2b`).

AI never publishes. Proposals are stored for review; a person copies verified values into the catalogue data files and applies them with the importer as before. This is the AI Engineer part of the project.

Rules as before: one migration chain (head `b7e4c1a9d2f3`), show me the migration and back up before touching my real database, no invented facts, tracker untouched, zero spending, never send personal tracker data to any provider (only public snapshot text).

## 1. What is extracted

Only these fields (the ones M5 will score):

`application_opens`, `application_deadline`, `deadline_note`, `funding_category`, `degree_levels`, `countries`, `intake_year`, `call_status`.

- Values must use the importer's formats (ISO dates, enum values, ISO country codes).
- A field is proposed only with an evidence quote. No quote means no proposal ("unknown"), never a guess.
- Identity fields (`source_key`, `scheme_slug`, `title`, `cycle`) always come from the existing catalogue record, never from a model.

## 2. Input text (same for all three extractors)

- Use the latest successful snapshot of each active source.
- Long pages (EDISS is ~18,000 characters) do not fit a small local model's context. Build one focused input per snapshot: lines mentioning dates, months, deadlines, funding, tuition, stipends, degrees, countries or eligibility, plus neighbouring lines, capped at about 6,000 characters. All three extractors get exactly the same input, so the comparison is fair. Record the input length and whether it was cut.

## 3. Guardrails (the important part)

- Structured output: Gemini's JSON response schema and Ollama's `format` with a JSON schema, temperature 0. The shape is `{field: {value, quote}}`.
- Quote check: after whitespace normalisation, each quote must appear in the snapshot text. A value whose quote is not found is rejected and recorded as rejected (this catches hallucinations).
- Validation: the accepted values plus the identity fields go through the importer's `validate_document()` (evidence kept outside the record, since the importer rejects unknown properties). Invalid values are rejected with the reason.
- Prompt injection: page text is data. The prompt says so, output is schema-constrained, and the quote check applies anyway. Add a test page that tries "ignore your instructions".
- Malformed model output, timeouts and rate limits (HTTP 429) become a recorded failed run, never a crash or a retry loop.

## 4. Storage (migration after `b7e4c1a9d2f3`, hand-written, tested on a throwaway database)

`extraction_runs`: id, snapshot_id (FK), extractor (`pattern`/`gemini`/`ollama`), model, prompt_version, input_chars, input_truncated, started_at, duration_ms, status (`ok`/`failed`), error, proposed (JSONB: field → value + quote), rejected (JSONB: field → value + reason), tokens_in/tokens_out when the provider reports them. Index on (snapshot_id, extractor).

Cache: if a run already exists for the same snapshot content hash, extractor, model and prompt version, reuse it unless `--force`. This keeps Gemini inside the free tier.

## 5. Providers

- Settings in `.env` (add placeholders to `.env.example`, never real keys): `LLM_PROVIDER` default for convenience, `GEMINI_API_KEY`, `GEMINI_MODEL` (a free-tier flash-lite model), `OLLAMA_HOST=http://localhost:11434`, `OLLAMA_MODEL=gemma4:e4b`.
- Keep dependencies minimal: plain HTTPS JSON calls are fine; justify any SDK you add. Never log the API key or full prompts with it.
- Gemini: space requests out (a few seconds apart), stop cleanly on 429 and report how many were done. The free tier lets Google use the input to improve its products; that is acceptable only because the input is public page text. Say so in docs.
- Ollama: runs locally only; the deployed backend never calls it. If Ollama isn't running, fail with a clear message.
- Look at commit `f134de0` (`gemini_client.py`) for reference only; don't restore it as it was.
- Pattern: adapt the restart worktree's patterns to work on the focused text lines. Drop EMMIR-specific code.

Prompts live in versioned files (e.g. `backend/extraction/prompts/v1.txt`), and the prompt version is stored with each run.

## 6. Commands (from `backend`)

- `python -m extraction.run --extractor pattern|gemini|ollama [--source-id N] [--limit N] [--force] [--dry-run]`
- `python -m extraction.review [--source-id N] [--extractor X]` — prints, per record and field: current catalogue value, each extractor's proposal, its quote, and whether the quote was verified. This is what I use to update the data files by hand.

## 7. Tests (no network in tests or CI)

Pattern extractor on fixtures; quote check (found, not found, whitespace differences); validation rejects bad dates or enums; identity fields can't be changed by a model; cache reuse and `--force`; fake Gemini and Ollama responses for success, malformed JSON, missing fields, 429 and timeout; the prompt-injection page. Add new test files to CI.

## 8. Real run (with my approval)

After the migration is applied (backup first): run `pattern`, then `ollama` (I'll make sure Ollama is running and games are closed), then `gemini`, on all successful snapshots. Show me per extractor: runs ok/failed, fields proposed, quotes verified vs rejected, validation rejections, average time, and tokens if reported. Then show `extraction.review` for two records. Don't change any catalogue data.

## 9. Docs

- `docs/EXTRACTION.md`: how it works, the guardrails, providers and privacy, how to review proposals and update the data files.
- `docs/CODEX_HANDOFF.md`: dated milestone note.
- `docs/PLAN.md`: M4 status.

## Finish

Focused commits. Run all checks (Alembic, importer, pipeline, extraction and integration tests, import preview, build, lint). Show `git diff --stat feat/personal-scholarship-tracker`, explain it in plain English for an interview, and ask me before pushing. Then push, open a PR with `gh`, wait for CI, report. Don't merge.
