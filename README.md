# Scholarship Tracker

**Helps Thai students see which master's and PhD scholarships in AI, data, cybersecurity and robotics are open, whether they can apply, and when each one closes, with a link to the official page.**

**Live site: [scholarship-tracker-m2mx.vercel.app](https://scholarship-tracker-m2mx.vercel.app)** (free hosting, so the first load can take a few seconds)

![The live catalogue: search, quick filters and scholarship cards ordered by closing date](docs/images/live-catalogue.png)

- 23 scholarships, each with its official link and the date it was last checked
- Official pages are fetched on a daily schedule, and readers are warned when one changes
- Two extractors (rules and a local AI model) are measured against reviewed values

## What I built

### Software Engineer
**200+ automated tests and CI on every pull request; deployed on Vercel + Neon with a read-only database role.**

After trying the first live version I redesigned it, from 1–2 scholarships per screen to 6 on a laptop and 3 on a phone. Built with React, TypeScript, FastAPI and PostgreSQL; one codebase runs as a read-only public site, or on my own computer with a private application tracker that is never hosted.

### Data Engineer
**The first scheduled run covered 20 official pages, flagged 1 that had changed and reported 2 that would not load.** Re-reading the flagged page confirmed that no recorded value had changed.

A scheduled GitHub Actions job fetches official pages politely (it obeys `robots.txt` and refusals), keeps a snapshot when the text changes, and flags the affected record without hiding it. Data changes are validated, previewed and applied in one transaction. → [How the pipeline works](docs/PIPELINE.md)

### AI Engineer
**Local Gemma 4 on an RTX 4060 (free, 6–7 s per page) drafts facts as JSON with quote and date guardrails; caught hallucinated dates that still passed the quote check.**

It runs through Ollama beside a rule-based baseline, with no paid API. Model output is only ever a draft: nothing is published without review. → [Guardrails](docs/EXTRACTION.md)

### Data Scientist
**Gemma matched 54 of 84 recorded values and the rules 19.** The rules were right more often when they answered (83% against 68%). A date check that looked good on the pages it was designed on mostly removed *correct* dates on new pages (3 of 4). These figures are agreement with AI-assisted labels, not accuracy.

An evaluation of both extractors, with the scoring rules fixed before any score was computed. → [Evaluation report](docs/EVALUATION.md)

## How it fits together

```mermaid
flowchart TD
    pages["Official scholarship pages"]

    subgraph mine["My computer"]
        extract["Extractors: rules and local Gemma<br/>quote and date checks"]
        report["Evaluation report"]
        review["Review of official pages<br/>I approve every import"]
        files["Data files in Git"]
        importer["Importer<br/>validate, preview, apply"]
    end

    subgraph hosted["Hosted on free tiers"]
        job["Daily page check<br/>GitHub Actions"]
        db[("PostgreSQL<br/>Neon")]
        api["Read-only API<br/>FastAPI on Vercel"]
        web["Website<br/>React on Vercel"]
    end

    pages --> extract
    extract --> report
    extract -.->|drafts as hints| review
    pages --> review
    review --> files
    files --> importer
    importer --> db
    pages --> job
    job -->|snapshots and change flags| db
    db --> api
    api --> web
```

## Tech stack

| Part | Used |
|---|---|
| Frontend | React 19, TypeScript, Vite |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL 17 (Docker locally, Neon online) |
| Pipeline and AI | GitHub Actions, Beautiful Soup, Ollama with Gemma |
| Hosting and CI | Vercel, GitHub Actions |

## Limits

- **Confirm every detail on the official page before applying.** For 17 of the 23 records an AI assistant read the official pages; the site says so on each. My spot check found 1 wrong value among the 12 I checked.
- **The catalogue is small** and does not list every scholarship.
- **Not every page is watched.** Some official sites refuse automated fetching, and the daily check covers only the main page or two for each record, not every page behind a value.
- **The evaluation is small:** 16 records, no human-verified answer key.
- **The private tracker is single-user and local.** The public "My list" is stored only in your browser.
- **Testing gaps:** no frontend unit tests, and no systematic testing on real phones or screen readers.

## How I built it

I built this with AI coding assistants (Codex and Claude Code). I made the design decisions and reviewed the work: each milestone started from a written brief and a plan I approved, and I merged the pull requests. The [briefs](docs/briefs) and the [development log](docs/CODEX_HANDOFF.md) show how it went.

## Run it locally

You need Docker, Python 3.11 or 3.12, and Node.js 20.19 or newer. These commands are for Windows PowerShell.

```powershell
git clone https://github.com/arsu-maehae/scholarship-tracker.git
cd scholarship-tracker
Copy-Item .env.example .env      # then set your own database password in .env
docker compose up -d db --wait

cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe seed.py
foreach ($file in 'scholarships', 'reviewed_2026-11-18', 'reviewed_global_2026-11-18', 'scholarships_sprint1') {
    .\.venv\Scripts\python.exe import_catalogue_json.py "data/$file.json" --apply
}
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd scholarship-tracker\frontend
npm ci
npm run dev                      # http://127.0.0.1:5173
```

Importer tests, from `backend`: `.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_import_catalogue_json.py -v`. [CI](.github/workflows/checks.yml) runs the full set on Python 3.11 and 3.12 against PostgreSQL, plus frontend lint and build.

## More

[Evaluation](docs/EVALUATION.md) · [Extraction](docs/EXTRACTION.md) · [Pipeline](docs/PIPELINE.md) · [Deployment](docs/DEPLOY.md) · [Plan](docs/PLAN.md)
