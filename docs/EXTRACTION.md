# Extraction with evidence

Extraction reads the stored text of each official page and proposes values for the catalogue, each with a quote from the page. A proposal is a draft. Nothing here changes a scholarship, its review state or `last_checked`: a person checks the official page, edits the data file and applies it with the importer.

The comparison is **a pattern baseline against local Gemma**. Gemini is an optional third extractor.

| Extractor | What it is | Where it runs |
| --- | --- | --- |
| `pattern` | Rules, no AI | This computer |
| `ollama` | Gemma (`gemma4:e4b`, or `gemma4:e2b` only if `e4b` is not installed) | This computer |
| `gemini` | Optional. Google Gemini free tier | Google's servers |

## Commands

Run from `backend`, with the database up and at the current Alembic head. On Windows, `python` is `.\.venv\Scripts\python.exe`.

| Command | What it does |
| --- | --- |
| `python -m extraction.run --extractor pattern` | Runs the rules on every source with a snapshot. |
| `python -m extraction.run --extractor ollama` | Runs local Gemma. Ollama must be running. |
| `python -m extraction.run --extractor gemini` | Runs Gemini if configured, otherwise says it is skipped. |
| `... --source-id N` / `--limit N` | One source, or at most N (lowest id first). |
| `... --force` | Runs again even if a cached run exists. |
| `... --dry-run` | Shows input sizes and cache hits. No model call, nothing written. |
| `python -m extraction.review [--source-id N] [--extractor X]` | Reads only: current value, each proposal, its quote and whether it was verified. |

Without `--extractor`, `LLM_PROVIDER` from `.env` is used.

## What is extracted

`application_opens`, `application_deadline`, `deadline_note`, `funding_category`, `degree_levels`, `countries`, `intake_year`, `call_status`, in the importer's formats. `source_key`, `scheme_slug`, `title` and `cycle` always come from the catalogue record.

## Input

All extractors receive the same text: the record's title and scheme name, then the page text of each active source as its latest successful snapshot saw it (an unchanged page keeps its text on an earlier snapshot, see `docs/PIPELINE.md`). The title and scheme name say which scholarship is meant on a page that covers several. They are context, not evidence: a quote must come from the page.

- A page of up to 6,000 characters goes in whole.
- A longer page keeps matching lines and their neighbours until 6,000 characters: deadlines and full dates, then other date mentions, then funding, then degrees, countries and eligibility. Lines stay in page order. The title and scheme name are not counted in the 6,000.
- Each run stores the input's length, whether the page was cut, and a hash of the input.

The pattern rules receive the header too but ignore it, so they cannot tell programmes apart.

## Guardrails

1. **Schema.** Gemini and Ollama are given a JSON schema, `{field: {value, quote}}`, at temperature 0. Any other key is recorded as ignored.
2. **Quote check.** After whitespace normalisation, the quote must appear in the snapshot text, with the same letters and case. No quote, a quote under 3 characters or a quote that is not there rejects the value.
3. **Validation.** Each value goes through the importer's `validate_document()` with the record's identity fields. If the opening date is after the deadline, both are rejected.
4. **Dates must be stated** (since `v2-date-support`; `v3-date-formats` reads more written forms, see below). `application_opens` or `application_deadline` is kept only if its quote contains that day, month and year; `intake_year` only if its quote contains that year. Otherwise it is rejected as "quote does not state this date" (or "year"). See below.
5. **Empty answers** (`unknown`, empty list, blank) are not proposals and not rejections.
6. **Failures** (malformed output, timeout, HTTP 429 and other errors) are stored as failed runs. There are no retries. A 429 or a refused request stops the whole command and says how many sources were tried.

### The date check

Accepted written forms, with English month names or their usual abbreviations: `3 March 2027`, `3rd of March, 2027`, `03-Mar-2027`, `March 3, 2027`, `2027-03-03`, `2027/03/03`, `03/03/2027`, `3.3.2027`.

Rejected: day and month without a year, a month or month range ("February - March"), a year alone, two-digit years, and a numeric date that reads two ways (`04/05/2027` could be 4 May or 5 April). In a range such as "1 - 15 March 2027" only the date written in full (15 March) counts. A quote cut from the middle of a longer number ("3 March 2027" out of "13 March 2027") does not count.

The rejected value and its quote are still stored and shown by `review`, so a person can read the page and decide. The check applies to every extractor. It shows that a date was not filled in, **not that it is the right date**: a quote about a study start or an old event passes if it states the date in full. `deadline_note` and the other fields are not checked this way.

**This guardrail was added after seeing the first real run on the same 7 pages.** The `v2-date-support` results below are therefore not a test on unseen data, and M5 must not present them as one. Only pages that were not part of that run could test it.

### v3: more written forms (2 December 2026)

`v3-date-formats` asks the same question and reads more forms. **Frozen in commit `4850403`**, with its tests written first (`backend/tests/test_extraction_dates_v3.py`), before any page of data batch 2 was opened. Prompt, input and pattern rules are unchanged.

Also accepted:

- A full stop after an ordinal: `November 16th. 2026`, `16th. November 2026`. Only after st, nd, rd or th.
- Thai Buddhist-era years (2500 to 2699, minus 543) in full dates: `07/07/2569` supports 7 July 2026.
- Thai month names and abbreviations, with or without spaces, and Thai digits.
- For `intake_year`, a Buddhist-era year only after `พ.ศ.`, `B.E.`, `พุทธศักราช` or `ปีการศึกษา` (academic year).

Still refused:

- A numeric date that reads two ways (`12.01.2027`, `12/01/2570`), two-digit years and dates without a year.
- A Thai year left unconverted: `2569` never supports the year 2569. v2 kept such a date.
- As an intake year, a budget year (`ปีงบประมาณ`, fiscal year) or a yearly round (`ประจำปี`), because neither says when study starts.

Limit, as in v2: any year that counts can come from a date that means something else, such as the year of a deadline.

**How v3 will be judged.** It was written after reading what v2 refused on the 18 pages of `docs/EVALUATION.md`, so those pages cannot test it and are not re-scored. It will be measured on the new pages of data batch 2, as an unseen test. `extraction/compare.py` gives what v2 would have kept from the same stored v3 runs, so no extra model calls are needed; `support.py` is v2, unchanged. For batch 2, run `python -m extraction.run --source-id N` for each new source only: without it, v3 would also run on the old pages.

### Prompt injection

Page text is data, and the prompt says so. A model cannot change identity fields, publish a record or set `last_checked`, because only the eight fields are read and nothing is applied.

**What the quote check does not do:** it proves the quote is on the page, not that it supports the value, and text planted in a page is on the page. In a trial on the fictional hostile page in `backend/tests/fixtures/injection_page.html` (29 November 2026, `gemma4:e4b`, prompt `v1-title-scheme`), the model ignored the orders to change the title and publish, but proposed `funding_category: full` and quoted a planted sentence that says no such thing; the quote was verified. **Read the quote before using a value.**

## Storage and cache

Each call is a row in `extraction_runs`: snapshot, extractor, model, prompt version, input hash and size, duration, status, error, `proposed`, `rejected` and token counts where the provider reports them.

A successful run is reused when the source, page content, input, extractor, model and prompt version are all the same. Failed runs are never reused. `PROMPT_VERSION` in `backend/extraction/__init__.py` covers the prompt, the schema, the input selection, the pattern rules and the guardrails: change it whenever any of them changes. Runs from earlier versions are kept. Each rejected entry's `check` says which guardrail refused it: `quote`, `value`, `support` (the date check) or `field`.

`review` shows, for each extractor, its newest successful run on the latest page content (whatever its model or version, which are printed), or its newest failure if none succeeded.

## Providers and privacy

Only public page text, the record's title and scheme name, and the fixed prompt are sent. Tracker data is never read by this code.

**Ollama** is called only on this computer: `OLLAMA_HOST` must be a local address, and no proxy is used. The deployed backend never calls it. If Ollama is not running, the command stops with a message.

**Gemini** runs only when both `GEMINI_API_KEY` and `GEMINI_FREE_TIER_CONFIRMED=true` are set; otherwise it prints "Gemini not configured, skipped". Confirm only for a key from a project with no billing: the code cannot check that. **On the free tier Google may use the input to improve its products** (Google's pricing page, checked 29 November 2026). That is acceptable here only because the input is public page text and catalogue names. Requests are 5 seconds apart, and the key is sent only in a header. The Gemini code is tested with fake replies and has **never been run against the real service**.

Settings are listed in `.env.example`. No SDK is used; both are plain JSON requests.

## Using a proposal

1. `python -m extraction.review --source-id N`.
2. Open the official page and confirm the value. The quote shows where to look; the page decides.
3. Edit the record in `backend/data/`, and set `last_checked` to the day you checked.
4. Preview with `import_catalogue_json.py`, then `--apply`.

## The pattern rules

Conservative by design: a rule proposes nothing when the page is unclear or disagrees with itself.

- Dates need day, month and year on a line that names the deadline or opening (or on the line after such a heading). Two different dates, or words like "or", "expected" or "extended", give nothing.
- `deadline_note` is proposed only when the deadline line also gives a time or time zone.
- `degree_levels` and `countries` need one line that names every value found, so one quote can support them.
- "A bachelor's degree" as a requirement and "applicants from Thailand" are not read as the funded level or the destination.

The date expressions come from the restart worktree's `extraction.py`. It only proposed deadlines, so the other rules are new. Rules and prompt were written from test fixtures, not tuned on the real snapshots; keep it that way, or the evaluation is not fair.

## Real runs (29 November 2026)

The 7 records with page text, run once under each version. Prompt, input and pattern rules are the same; v2 adds only the date check. These are counts of what each extractor did, **not accuracy**; M5 measures that.

| | `pattern` v1 | `pattern` v2 | `gemma4:e4b` v1 | `gemma4:e4b` v2 |
| --- | --- | --- | --- | --- |
| Runs ok / failed | 7 / 0 | 7 / 0 | 7 / 0 | 7 / 0 |
| Fields proposed | 11 | 11 | 40 | 33 |
| Quotes verified / rejected | 11 / 0 | 11 / 0 | 43 / 2 | 43 / 2 |
| Validation rejections | 0 | 0 | 3 | 3 |
| Not stated in quote | – | 0 | – | 7 |
| Average time per page | under 1 ms | 2 ms | 6.7 s | 7.1 s |
| Tokens in / out | not reported | not reported | 11,152 / 2,471 | 11,152 / 2,471 |

Both versions are kept in `extraction_runs` (`prompt_version` tells them apart). Each extractor gave identical values and quotes in v1 and v2 on all 7 pages, so the whole difference is the check: it rejected Gemma's 6 dates and one intake year (Global Korea, 2025). Under v2 neither extractor proposes any opening or deadline date for these pages. `review` shows the v2 runs.

No catalogue row changed. The observations below come from reading each v1 value against its quote; the official pages were not re-checked.

### Known limit: a verified quote is not support

- **Dates were the worst case in v1.** Gemma proposed 6 opening or deadline dates on 4 records. None of the 6 quotes states the proposed date, yet all were marked verified and passed validation. EDISS's study start ("August 2027") became both the opening date and the deadline; DAAD's "1 June" was given a year; Global Korea's "February - March" was given days and a year; the NL Scholarship quote has no date at all. `pattern` proposed no dates. v2 rejects all 6.
- Other fields are still accepted in v2: `funding_category: full` for Chevening from a sentence about opportunity, `partial` for MEXT from a monthly amount, and an intake year (2018, which the quote does state) and call status for Fulbright from a 2018 news item.
- `pattern` also read an FAQ question ("Is the Fulbright grant fully funded?") as full funding and a DAAD entry requirement as a funded bachelor's level.

**Even in v2, check on the official page that a date is for this call and means what the field says.**

### Other things the run showed

- `pattern` reads "bachelor's or master's programme" as master only, and "Master's or Doctoral programs" as PhD only.
- When Gemma had no quote or no value it sometimes sent `"N/A"` or `"None"` instead of leaving the field out. These are counted as rejections.

The rules and prompt were not changed after seeing these results. The only change made in response is the date check.

## Limits

- A cut page can lose the line that matters.
- One snapshot covers one page. A record with several sources gets separate proposals.
- A page can describe another year or programme than the record's `cycle`. Check it.
- Pages without a successful snapshot are skipped; check those by hand.

## Tests

`python -m unittest discover -s tests -p "test_extraction*.py" -v` (offline: SQLite and fake replies; opening a connection fails the test). CI runs it, and the PostgreSQL integration suite covers storage on a real database.
