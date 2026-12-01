# Deploying the public catalogue

Written 30 November 2026 (M6). **Nothing is hosted yet.** Add the live addresses below after go-live.

- Site: _not yet_
- API: _not yet_

## What runs where

| Part | Where | Holds |
| --- | --- | --- |
| Frontend (static files) | Vercel | The catalogue screens and "My list" |
| API (Docker, `backend/Dockerfile`) | Render | Read-only catalogue routes. No tracker routes |
| Database | Neon PostgreSQL | Schemes, published records, sources and the snapshots the daily check makes |
| Daily page checks | GitHub Actions, `.github/workflows/page-checks.yml` | Runs `pipeline.run`, then `pipeline.report` |
| Private tracker, extraction, imports | Your PC | Personal data stays here only |

A visitor's "My list" is kept in their own browser and is never sent anywhere.

## Settings

| Where | Name | Value |
| --- | --- | --- |
| Render | `APP_MODE` | `public` (the Dockerfile already defaults to it) |
| Render | `DATABASE_URL` | The connection string of the **reader** role |
| Render | `FRONTEND_ORIGIN` | The site's address, such as `https://name.vercel.app`: no path, no trailing text |
| Vercel | `VITE_APP_MODE` | `public` |
| Vercel | `VITE_API_BASE` | The API's address, such as `https://name.onrender.com`: no path |
| GitHub, repository secret | `DATABASE_URL_WRITER` | The connection string of the **writer** role |

Locally none of these are needed: `APP_MODE` defaults to `local`, the `POSTGRES_*` settings work as before and `VITE_API_BASE` stays empty.

**Never put a hosted connection string in `.env`, a file, a commit or a chat.** Local mode refuses a database that is not on this computer, because it mounts the tracker.

What the code does with these:

- Public mode never imports the tracker routes, allows browser reads from `FRONTEND_ORIGIN` only, and requires SSL (`sslmode=require` is added if the string has none).
- Any other `APP_MODE`, a missing or wildcard origin, or an unusable address stops startup. The message does not repeat the address.
- A public frontend build without an `https` `VITE_API_BASE` fails, and so does a Vercel build without `VITE_APP_MODE=public`.

## Host settings

- **Render:** a Web Service on the free instance type, runtime Docker, branch `main`, root directory `backend`, health check path **`/health`**. Do not use `/health/db` there: it queries the database, and regular checks could stop Neon from sleeping and use up its compute hours.
- **Vercel:** branch `main`, root directory `frontend`, framework Vite (build `npm run build`, output `dist`). The app uses `#/` addresses, so no rewrite rules are needed. Preview deployments have other addresses, so the API refuses them.
- Choose the same region for Neon and Render.
- If a service asks for a payment card or a paid plan, stop.

## First setup

1. **Neon:** create the project. Copy the owner connection string (the direct one, not the pooled one).
2. **Migrate**, from the project root, in your own PowerShell window. Paste the string at the hidden prompt. Type `powershell.exe` with its extension: on the owner's PC a bare `powershell` finds an empty file in `System32` first, and Windows asks which app should open it.

   ```powershell
   powershell.exe -ExecutionPolicy Bypass -File scripts\online_catalogue.ps1 -Step migrate
   ```

3. **Roles:** open `backend/deploy/roles.sql`, paste it into the Neon SQL editor, replace `CHANGE_1` and `CHANGE_2` with two different long passwords, and run it once. This prints one suitable password, using only characters that are safe inside a connection string:

   ```powershell
   backend\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(24))"
   ```

   The reader and writer connection strings are the owner's string with the user and password replaced. Store them in a password manager. The SQL editor may keep the statement in its history.
4. **Load** the catalogue with the writer string:

   ```powershell
   powershell.exe -ExecutionPolicy Bypass -File scripts\online_catalogue.ps1 -Step load
   ```

5. **GitHub:** add the writer string as the repository secret `DATABASE_URL_WRITER`.
6. Merge the code into `main`, then set up Render and Vercel with the settings above. Set `FRONTEND_ORIGIN` again once Vercel has given the real address.

## Database roles

| Role | May | Used by |
| --- | --- | --- |
| Owner | Everything | Migrations only |
| `catalogue_writer` | Read, add and change schemes, scholarships, sources and snapshots. No deleting, no tracker tables, no schema changes | Imports and the daily check |
| `catalogue_reader` | Read schemes and scholarships | The public API |

The integration suite runs `roles.sql` and checks these limits.

### Future catalogue tables need grants for the two roles

A migration that adds a catalogue table gives **neither role any access to it**. Until the grants are run, an API route that reads the table fails, and an import or daily check that uses it reports a failed database operation. A new column on an existing table needs nothing.

After running the migration, run what the new table needs as the owner role (Neon SQL editor), replacing `new_table`:

```sql
GRANT SELECT ON new_table TO catalogue_reader;                  -- only if the public API reads it
GRANT SELECT, INSERT, UPDATE ON new_table TO catalogue_writer;  -- only if imports or the daily check use it
GRANT USAGE ON SEQUENCE new_table_id_seq TO catalogue_writer;   -- if the writer adds rows with an automatic id
```

In the same change, add those lines to `backend/deploy/roles.sql`, so a rebuilt database gets them, and extend the role checks in `tests/test_postgresql_integration.py`. Tracker and other private tables get no grants.

## Updating the online catalogue after an import

Do the usual local steps first (preview, apply, commit the data file), so the repository files are the newest version. Then, from the project root:

```powershell
powershell.exe -ExecutionPolicy Bypass -File scripts\online_catalogue.ps1 -Step load
```

It previews every change and saves only after you type `apply`; then it previews the source list and asks again. No redeploy is needed. The output holds no connection details.

What is loaded: published records, records named in `data/sources.json` (today one draft, GIST), and records already online, so unpublishing reaches the site. Other drafts stay local. The loader never deletes.

`-Step report` prints the data quality report of the online database.

The importer rules apply online too: an older `last_checked` than the stored one is refused, and only a newer one clears "Official page changed". The online database keeps its own change marks and snapshots; they are not copied to or from your PC.

## Redeploying

- Render and Vercel redeploy when `main` changes (if automatic deploys are on). Both dashboards can also redeploy by hand.
- A change with a migration: run `-Step migrate` with the owner string first, then merge. A new catalogue table also needs grants (see "Future catalogue tables need grants").
- Neon's free restore window is short (6 hours). The catalogue can be rebuilt from the repository with `migrate` and `load`; snapshot history cannot.

## Daily page checks

- Runs once a day (scheduled for 08:23 Bangkok; GitHub may start it late or skip a run). It can run only from `main`.
- **See results:** GitHub → Actions → "Official page checks" → a run. The report is on the run's summary page; the fetch of each source is in the log.
- **Run by hand:** the same page → "Run workflow".
- It never extracts or imports, and never changes facts or `last_checked`. It only stores snapshots and marks changed records.
- A page that fails to load does not fail the run; read the report. A run fails (and GitHub notifies you) when the database cannot be used.
- The repository is public, so **these logs and reports are public**. Database commands run through `python -m deploy.safe_run`, which removes every part of the connection string and withholds error details. For a failure, it shows the error type; reproduce it from your PC for more. `tests/test_deploy_safety.py` checks this.
- The first online run only creates baselines, so it cannot see changes made before it.
- A site may refuse GitHub's servers. Do not work around it: check by hand and, if you decide, add it to `manual_only`.
- Sources change only when you run `-Step load` after editing `data/sources.json`.
- GitHub disables scheduled workflows in a public repository after 60 days without activity. Re-enable it on the Actions page.

## Free-tier limits

Read from the official pages on 30 November 2026. Check them again before relying on a number.

| Service | Limits read | Not stated on the pages read |
| --- | --- | --- |
| [Neon](https://neon.com/docs/introduction/plans) | No card. 1 GB storage per project, 100 compute-hours and 5 GB egress a month, sleeps after 5 idle minutes (cannot be turned off), 6-hour restore window | |
| [Render](https://render.com/docs/free) | Free web service sleeps after 15 idle minutes, about a minute to wake; 750 hours a month; may restart at any time; no shell | Card requirement, Docker on free, bandwidth and build amounts (shown in the dashboard) |
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | Free, 100 GB transfer and 100 deployments a day; over a limit, wait up to 30 days | Card requirement; non-commercial terms are in documents not read |
| [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | Standard runners are free for public repositories | Schedule behaviour above comes from a summary of the events page, not exact wording |

## When something sleeps or runs out

- **API asleep:** the first visit takes about a minute. The site says "The server is waking up". If a request fails, it suggests trying again.
- **Database asleep:** it wakes on the next query, normally within seconds. The API waits up to 15 seconds for a connection.
- **Neon compute-hours or egress used up:** the database stops until the next month; the site shows errors and the daily check fails. **Storage full:** reads work, writes fail.
- **Render hours used up:** the API is suspended until the next month. The frontend still loads, and My list still shows saved titles, statuses and notes, but not deadlines.
- Do not add a "keep awake" ping. It would use up the free hours.

## Privacy and known limits

- Search words and filters reach the API, and the host's access logs may keep them. The saved list and notes do not leave the browser.
- The pages load fonts from Google Fonts.
- Stored page text grows only when a page changes. Failed pages with too little text still store an 8 KB sample each day.
- Online record ids differ from local ids, so a detail link works only on the site it came from. "My list" uses the stable `source_key`.
- Two older records list countries or fields in another order online than locally.
- The API has no rate limit.
