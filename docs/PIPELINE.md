# Official source pipeline

The pipeline fetches each scholarship's official pages, keeps a text snapshot of every attempt, and marks a record whose page changed after it was last checked. It never edits scholarship facts, never changes `review_state` and never advances `last_checked`.

Run every command from `backend`, with the database up and at Alembic head `b7e4c1a9d2f3`.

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

`sync` gives every record that has an `official_url`, except archived ones, a `primary` source, and adds the extra pages in `data/sources.json`. A source whose URL changed or was removed becomes inactive; it and its snapshots are kept. Run `sync` again after changing the catalogue or the file.

The report lists failing sources (called dead after 3 failures in a row), records changed since they were checked, records not checked for 90 days or never, and published records without a deadline. Findings do not change the exit code. It exits with 1 only if the database cannot be read, and `run` does the same: a page that fails to download is a recorded result.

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

## How a change is detected

- The page is reduced to its visible text: scripts, styles, menus and footers are removed, and each block becomes one line. A SHA-256 hash of that text is compared, so changes to markup, scripts, tracking or whitespace do not count.
- A source's first successful snapshot is a baseline. So is the first one after a newer `last_checked`, if the earlier snapshot was taken before that day. Days are counted in Asia/Bangkok, and a snapshot from the day of the check is comparable.
- A different hash sets `scholarships.source_changed_at`. The record stays published, and its card and detail page say "Official page changed after our last check — confirm details on the official website". A record that was never checked is not marked.
- Failed attempts are stored with their error and are skipped when comparing.

## Clearing a change

Check the official page, correct the record if needed, and import it with a new `last_checked`. The importer clears the mark only when that date is newer than the stored one **and** on or after the day the change was detected. The preview shows `source_changed_at: ... -> null` when it will.

## Safety rules

- HTTPS on port 443 only, with no credentials in the URL.
- A host is refused if any of its addresses is not public: loopback, private, link-local (including cloud metadata), shared, multicast or reserved. The connection goes to a checked address, and every redirect is checked again.
- Each address is tried in turn, IPv4 first.
- At most 3 redirects, 1 MB per page and about 15 seconds per page, not counting politeness waits.
- HTML only. Anything else is recorded as an unsupported content type. Compressed and cut-off responses are refused.
- `robots.txt` is obeyed on every host, redirects included, and downloaded with the same safe fetcher. 401 or 403 means keep out; other 4xx means no rules; if it cannot be read (429, server or network error) the host is skipped for that run.
- At least 5 seconds between requests to a host, or the site's `Crawl-delay` if longer. A site asking for more than 60 seconds is skipped.
- The User-Agent names the project and links to its GitHub repository.
- Stored text is capped at 200,000 characters. The hash covers the whole page.
- A page with fewer than 200 characters of visible text is a failure, not a baseline.

## When a source fails

Open the official page in a browser and check it by hand. Do not work around a site that refuses automated requests or needs JavaScript.

- "Disallowed by robots.txt" means a rule covers the page, **or** `robots.txt` itself answered 401 or 403. The message does not say which.
- "Almost no visible text" does not say why. The HTML of a failed attempt is not kept, so the cause cannot be read from the database.

## Known limits

- An edit made between the last human check and the first snapshot cannot be detected.
- Pages that need JavaScript, refuse automated requests or exceed 1 MB show as failures. Check those by hand.
- A page with rotating content (news lists, today's date, counters) may be marked often.
- A bot-check page that answers 200 with enough text looks like a changed page.
- Python's `robotparser` does not understand `*` or `$` inside rules.
- The time limit does not strictly bound a server that sends its headers very slowly.
- IPv4 fallback is tested with a fake network, not yet on GitHub's runners.

## Scheduling (Day 6, not enabled yet)

A GitHub Actions workflow on a schedule will run `python -m pipeline.run` and then `pipeline.report` against the hosted (Neon) database, with the connection details held in repository secrets. Scheduled workflows run only from the default branch, so `feat/personal-scholarship-tracker` is merged into `main` first. Sources are still changed by hand with `sync`.
