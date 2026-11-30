# Official source pipeline

The pipeline fetches each scholarship's official pages, keeps a snapshot of every attempt, and marks a record whose page changed after it was last checked. It never edits scholarship facts, never changes `review_state` and never advances `last_checked`.

Run every command from `backend`, with the database up and at the current Alembic head. The stored snapshot text is what `docs/EXTRACTION.md` reads.

## Commands

| Command | What it does |
| --- | --- |
| `python -m pipeline.sources sync` | Preview of the source list. Writes nothing. |
| `python -m pipeline.sources sync --apply` | Saves it. |
| `python -m pipeline.run` | Fetches every active source and stores a snapshot of each attempt. |
| `python -m pipeline.run --source-id N` | Fetches one source. |
| `python -m pipeline.run --limit N` | Fetches at most N sources, lowest id first. |
| `python -m pipeline.run --dry-run` | Fetches and prints the results. Writes nothing. |
| `python -m pipeline.report` | Prints the data quality report. Reads only. |

On Windows, `python` is `.\.venv\Scripts\python.exe`.

`sync` gives every record that has an `official_url`, except archived ones, a `primary` source, and adds the extra pages in `data/sources.json`. A source whose URL changed, was removed or is now manual-only becomes inactive; it and its snapshots are kept. Run `sync` again after changing the catalogue or the file.

The report lists failing sources (called dead after 3 failures in a row), manual-only sources, records changed since they were checked, records not checked for 90 days or never, and published records without a deadline. Findings do not change the exit code. It exits with 1 only if the database or `data/sources.json` cannot be read; `run` exits with 1 only for the database or an unknown `--source-id`. A page that fails to download is a recorded result.

## Adding a source

1. Find the page on the scholarship's official site.
2. Add it to `backend/data/sources.json`:

   ```json
   {
     "schema_version": 1,
     "sources": [
       {"source_key": "the-record-source-key", "url": "https://official.example/funding", "kind": "funding"}
     ]
   }
   ```

   `kind` is `funding`, `faq` or `other`. The primary page always comes from `official_url`.
3. Preview with `sync`, then `sync --apply`.

The whole file is validated first: exact properties, public HTTPS URLs, known `source_key` values and no duplicates, including a repeat of the record's own official URL.

## Manual-only sources

When a site refuses the pipeline, list the page under `manual_only` in `data/sources.json` with a one-line reason, then run `sync --apply`:

```json
"manual_only": [
  {"source_key": "the-record-source-key", "url": "https://official.example/award", "reason": "Refused with HTTP 403 on 2026-11-29."}
]
```

The URL must be the record's official URL or one of its extra pages. Its source becomes inactive, so `run` does not request it, and the report lists it apart from failures with the date the record was last checked. Check these pages by hand. Remove the entry and run `sync --apply` to fetch the page again. Until `sync --apply` has run, the report says `STILL FETCHED`.

## How a change is detected

- The page is reduced to its visible text: scripts, styles, menus and footers are removed, and each block becomes one line. A SHA-256 hash of that text is compared, so changes to markup, scripts, tracking or whitespace do not count.
- A source's first successful snapshot is a baseline. So is the first one after a newer `last_checked`, if the earlier snapshot was taken before that day. Days are counted in Asia/Bangkok, and a snapshot from the day of the check is comparable.
- A different hash sets `scholarships.source_changed_at`. The record stays published, and its card and detail page say "Official page changed after our last check — confirm details on the official website". A record that was never checked is not marked.
- Failed attempts are stored with their error and are skipped when comparing.
- Every successful snapshot keeps its hash. The page text is stored only when the hash differs from the source's previous successful snapshot, so the newest stored text is the page as it is now. Extraction reads that text; the date `extraction.review` shows is when this version was first seen. Snapshots saved before M6 keep their text.

## Clearing a change

Check the official page, correct the record if needed, and import it with a new `last_checked`. The importer clears the mark only when that date is newer than the stored one **and** on or after the day the change was detected. The preview shows `source_changed_at: ... -> null` when it will.

## Safety rules

- HTTPS on port 443 only, with no credentials in the URL.
- A host is refused if any of its addresses is not public: loopback, private, link-local (including cloud metadata), shared, multicast or reserved. The connection goes to a checked address, and every redirect is checked again.
- Each address is tried in turn, IPv4 first.
- At most 3 redirects, a hard cap of 5 MB per response and about 15 seconds per page, not counting politeness waits.
- HTML only. Anything else is recorded as an unsupported content type. Cut-off responses are refused.
- The request asks for no compression. gzip and deflate are still accepted, with the same 5 MB cap on the download and on the decompressed page; damaged or other encodings are refused.
- `robots.txt` is obeyed on every host, redirects included, and downloaded with the same safe fetcher, with its own 15-second limit. 401 or 403 means keep out; other 4xx means no rules; if it cannot be read (timeout, 429, server or network error) the host is skipped for that run.
- At least 5 seconds between requests to a host, or the site's `Crawl-delay` if longer. A site asking for more than 60 seconds is skipped.
- The User-Agent names the project and links to its GitHub repository.
- Stored text is capped at 200,000 characters. The hash covers the whole page.
- A page with fewer than 200 characters of visible text is a failure, not a baseline.

## When a source fails

Open the official page in a browser and check it by hand. Do not work around a site that refuses automated requests or needs JavaScript.

| Reason | Meaning |
| --- | --- |
| `A robots.txt rule disallows this page.` | A rule covers the page. |
| `robots.txt answered HTTP 401` or `403` | The site closed `robots.txt` itself, so the whole host is left alone. |
| `robots.txt timed out (limit 15 seconds)` | No answer in time; the page was not requested. |
| `HTTP 403.` and other statuses | The page request was answered with that status. |
| `Almost no visible text` | See below. |

For "Almost no visible text", the first 8 KB of raw HTML is stored under the reason in `source_snapshots.error`; `run` and the report print only the reason. The sample shows whether the page is a JavaScript shell, a bot check (for example a script loading `_Incapsula_Resource`) or real content the text extraction missed. If the sample stops inside `<head>`, it cannot tell.

## Known limits

- An edit made between the last human check and the first snapshot cannot be detected.
- Pages that need JavaScript, refuse automated requests or exceed 5 MB show as failures. Check those by hand.
- A page with rotating content (news lists, today's date, counters) may be marked often.
- A bot-check page that answers 200 with enough text looks like a changed page.
- Python's `robotparser` does not understand `*` or `$` inside rules.
- The time limit does not strictly bound a server that sends its headers very slowly.
- IPv4 fallback is tested with a fake network, not yet on GitHub's runners.

## Scheduling (milestone M6, not enabled yet)

A GitHub Actions workflow on a schedule will run `python -m pipeline.run` and then `pipeline.report` against the hosted (Neon) database, with the connection details held in repository secrets. Scheduled workflows run only from the default branch, so `feat/personal-scholarship-tracker` is merged into `main` first. Sources are still changed by hand with `sync`.
