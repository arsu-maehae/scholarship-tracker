# Deploying the public catalogue

Written 30 November 2026 (M6), API host changed 1 December. **Live since 1 December 2026.** The first scheduled page check had not run by 18:30 Bangkok that day; hand-run checks work.

- Site: https://scholarship-tracker-m2mx.vercel.app (Vercel project `scholarship-tracker-m2mx`)
- API: https://scholarship-tracker-gamma.vercel.app (Vercel project `scholarship-tracker`; project names differ from the folder names)

**Render is not used.** On 30 November it asked for a payment card even with the Free instance type ($0) selected; no card was entered and no service was created. The owner then approved Vercel for the API.

## What runs where

| Part | Where | Holds |
| --- | --- | --- |
| Frontend (static files) | Vercel project, root `frontend` | The catalogue screens and "My list" |
| API (Python 3.12 function) | A second Vercel project, root `backend` | Read-only catalogue routes. No tracker routes |
| Database | Neon PostgreSQL | Schemes, published records, sources and the snapshots the daily check makes |
| Daily page checks | GitHub Actions, `.github/workflows/page-checks.yml` | Runs `pipeline.run`, then `pipeline.report` |
| Private tracker, extraction, imports | Your PC | Personal data stays here only |

A visitor's "My list" is kept in their own browser and is never sent anywhere.

## Settings

| Where | Name | Value |
| --- | --- | --- |
| API project | `APP_MODE` | `public` |
| API project | `DATABASE_URL` | The **reader** role's connection string, with the **pooled** host (`-pooler`) |
| API project | `FRONTEND_ORIGIN` | The site's address, such as `https://name.vercel.app`: no path, no trailing text |
| Site project | `VITE_APP_MODE` | `public` |
| Site project | `VITE_API_BASE` | The API's address, such as `https://name-api.vercel.app`: no path |
| GitHub, repository secret | `DATABASE_URL_WRITER` | The connection string of the **writer** role |

Locally none of these are needed: `APP_MODE` defaults to `local`, the `POSTGRES_*` settings work as before and `VITE_API_BASE` stays empty.

**Never put a hosted connection string in `.env`, a file, a commit or a chat.** Local mode refuses a database that is not on this computer, because it mounts the tracker.

What the code does with these:

- Public mode never imports the tracker routes, allows browser reads from `FRONTEND_ORIGIN` only, and requires SSL (`sslmode=require` is added if the string has none).
- Any other `APP_MODE`, a missing or wildcard origin, or an unusable address stops startup. The message does not repeat the address.
- A public frontend build without an `https` `VITE_API_BASE` fails, and so does a Vercel build without `VITE_APP_MODE=public`.

## Host settings

Two Vercel projects import this repository. Set the variables for **Production** only, and keep **Enable access to System Environment Variables** ticked: the code and the build checks read `VERCEL`.

- **API project:** Root Directory `backend`. `backend/vercel.json` runs it in Singapore (`sin1`, beside Neon) and deploys `main` only. `backend/.python-version` asks for Python 3.12. The entry point is `app` in `main.py`.
- **Site project:** Root Directory `frontend`, framework Vite (build `npm run build`, output `dist`). The app uses `#/` addresses, so no rewrite rules are needed. `frontend/vercel.json` deploys `main` only.
- Deployment Protection must leave the **production** address public (Standard Protection).
- The API project's Functions page shows `iad1` as its default with an "Overridden" badge. `vercel.json` wins: on 1 December every response carried `x-vercel-id: sin1::sin1::…`.
- `/health` does not touch the database; `/health/db` does. Do not point any uptime or "keep awake" service at either.
- If a service asks for a payment card or a paid plan, stop.

On Vercel the code opens a connection per request and leaves pooling to Neon's pooler (`settings.engine_options`). Migrations, imports and the daily check keep using direct (not pooled) strings.

`backend/Dockerfile` is not used by Vercel. It still builds the same API for a host that runs containers.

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
6. Merge the code into `main`, then create the API project and the site project with the settings above. Build the reader string with the pooled host and test it with `-Step load`: the preview must show no changes, and then press Enter without applying. Give the API a placeholder `FRONTEND_ORIGIN` such as `https://placeholder.invalid`, correct it once the site has its address, and redeploy the API.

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

- Both Vercel projects redeploy when `main` changes; other branches are not deployed. The dashboard can also redeploy by hand. A changed environment variable takes effect only on a new deployment.
- Vercel does not wait for CI. Merge only after the checks on the pull request pass.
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
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | Free; a month: 1 million function calls, 4 active CPU-hours, 360 GB-hours of memory, 100 GB transfer; 100 deployments a day; functions up to 300 s; one region; runtime logs kept 1 hour; over a limit, wait up to 30 days. [Terms](https://vercel.com/legal/terms): "personal or non-commercial use" only, and Vercel may shut down Hobby projects | Cold-start or sleep behaviour; card requirement (the owner's account was opened without one) |
| [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | Standard runners are free for public repositories | Schedule behaviour above comes from a summary of the events page, not exact wording |

## When something sleeps or runs out

- **API idle:** a function starts when a request arrives, so the first visit can be slower. After four seconds the site says "The server is waking up". If a request fails, it suggests trying again.
- **Database asleep:** it wakes on the next query, normally within seconds. The API waits up to 15 seconds for a connection.
- **Neon compute-hours or egress used up:** the database stops until the next month; the site shows errors and the daily check fails. **Storage full:** reads work, writes fail.
- **Vercel limit reached:** the feature stops for up to 30 days. If only the API stops, My list still shows saved titles, statuses and notes, but not deadlines.
- Do not add a "keep awake" ping. It would use up Neon's compute hours.

## Privacy and known limits

- Search words and filters reach the API, and the host's access logs may keep them. The saved list and notes do not leave the browser.
- The pages load fonts from Google Fonts.
- Stored page text grows only when a page changes. Failed pages with too little text still store an 8 KB sample each day.
- Online record ids differ from local ids, so a detail link works only on the site it came from. "My list" uses the stable `source_key`.
- Two older records list countries or fields in another order online than locally.
- The API has no rate limit.
