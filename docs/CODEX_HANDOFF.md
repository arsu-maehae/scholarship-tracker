# Scholarship Tracker - continuation handoff

The owner requested a manual scholarship tracking app only. The previous URL intake, Gemini extraction, discovery and refresh work is retired for now, not forbidden; `docs/PLAN.md` is the direction from 28 November 2026 (see the note below). Keep the local app, personal records, source references, existing catalogue, and Alembic history. Never reset the database or expose credentials.

Work is on `feat/personal-scholarship-tracker`; the tracker and cleanup changes were committed and pushed through `cb587bf` on 28 November 2026. Revision `2a0b2c3d4e5f` was already applied locally and must remain in migration history. Previously saved source snapshots remain available; users add and edit scholarship details manually. The ignored root `.env` has Gemini disabled, and its existing key is retained without being displayed.

The tracker supports application records, notes, progress, deadlines, tasks, archive and restore. The scholarship details view has sections for overview, funding, programme, process, progress and tasks. Browser walkthrough and final milestone verification remain pending; see the scope note in the build plan.

## 28 November 2026 - Day 0 cleanup

Committed and pushed: `fa668b2` (retire Gemini extraction), `657c258` (detail fields and source snapshots, revision `2a0b2c3d4e5f`), `5595840` (sectioned details view), `cb587bf` (docs and database env example). GitHub Actions passed for `cb587bf` (backend and frontend jobs).

Verified locally before committing: one Alembic head and database current at `2a0b2c3d4e5f`; `alembic check` found no differences; 17 importer tests; PostgreSQL integration test on a temporary database; import preview of `data/scholarships.json` showed 5 unchanged; frontend build and lint; health, docs and tracker read endpoints. The local database had no applications.

Direction: `docs/PLAN.md` (v2, `cbdf276`) governs this week. The base branch is `feat/personal-scholarship-tracker`. Day 1 follows the rewritten `docs/briefs/DAY1_DEADLINES.md` in a new session. AI extraction returns on Day 4; `f134de0` holds the old Gemini client and fetcher for reference.

Restart review (28 November, read-only): `restart/scholarship-tracker` (`caec967`) passed its backend and frontend tests on an exported copy with a temporary PostgreSQL 18 cluster, uses no AI or paid service, and has no catalogue search. Owner decision:

- Bring over later (Days 3-5): `official_page.py`, `html_blocks()` and the pattern extraction.
- Leave behind: its tracker, checker, student profile and revisions `3a0b2c3d4e5f` to `8a0b2c3d4e5f`. Never copy its `models.py`.
- Keep its worktree and Docker volume.

## 28 November 2026 - Day 1: catalogue search, deadlines, add to tracker

Branch `feat/catalogue-search-deadlines`, based on `feat/personal-scholarship-tracker`. The PR goes back into that branch, not `main`.

- Search restored from `main`: `backend/catalogue.py` holds `/api/schemes`, `/api/filter-options` and `/api/scholarships` (published only, AND filters, `field_match`, pagination). API version 0.4.0. The UI opens on "Find scholarships"; "My applications" is one click away.
- New Alembic head `470702a0dda2` (after `2a0b2c3d4e5f`): nullable `application_opens`, `application_deadline`, `deadline_note`, constraint `ck_scholarships_application_dates`, index on the deadline. Applied to the local database. The backup taken just before is in `C:\Users\s6601\work\backups\` (outside the repository).
- Importer accepts the three fields: omission preserves, `null` clears, opening after deadline is rejected, also after merging with the stored row.
- Search parameters `closing_within_days` (1-365), `hide_past_deadlines` and `sort=deadline` (upcoming soonest first, then past most recent first, then unknown, then id). "Today" is `catalogue.bangkok_today()`.
- "Add to my tracker" uses the existing tracker routes; no tracker backend change. Copied: title, scheme (as provider), official URL, cycle, intake year, destinations, degrees, funding (unknown category omitted), deadline note (as "Dates as stated"), and the deadline as an official deadline with no time or zone. Not copied: opening date, application URL, fields of study, description, call status.
- No scholarship facts or `last_checked` values changed. All 12 local records still have the three new fields empty.

Verified: one head, `alembic check` clean; migration upgrade, downgrade and upgrade on a throwaway database; 24 importer tests; PostgreSQL integration test on a throwaway database; all three data files preview as unchanged (12 records); frontend build and lint; catalogue and tracker reads and 422 responses on the local database. A scripted headless Edge click-through (30 checks) ran against a throwaway database with fake `[TEST]` records; the script was temporary and is not in the repository. The owner then did a browser walkthrough and reported that it works.

Open items:

- Day 6: the public deploy must hide "Add to my tracker" along with the tracker routes; today the button always shows.
- The duplicate check matches official URL and cycle. If either is edited in the tracker, adding the scholarship again creates a second application.
- Call status and deadline are recorded separately, so a card can show "Call open" with "Deadline passed". Check both when verifying records.
- CI builds the frontend but does not run lint.
- The tracker screen uses the browser's local date for "Overdue"; the catalogue uses Asia/Bangkok.
- Day 6: merge into `main` after CI passes, before enabling the cron, because scheduled workflows run only from the default branch (now in `docs/PLAN.md`).
- Before Day 3: `official_page.py` takes the first address in sorted order, which may be IPv6 and fail on GitHub's runners (from reading the code, not tested).
- `intake.py` and `test_intake.py`, behind the build plan's "12 mocked intake checks", are not in Git history; only compiled leftovers remain. Not recreated.
- The duplicate check now applies when the cycle is blank (0 affected records on 28 November). Follow up with a test.
- The details view can still show saved source evidence, but no screen creates it. "Back to applications" discards unsaved edits without warning.
- `README.md` is empty.

## 28 November 2026 - Day 2: detail page, keyword search, API tests, tracker fixes

Branch `feat/catalogue-detail-search`, based on `feat/personal-scholarship-tracker` after PR #2. The PR goes back into that branch.

- `GET /api/scholarships/{id}`: published records only, every list field plus `description`. Draft, needs_review, archived and missing ids return the same 404; ids outside 1 to 2147483647 return 422.
- `q` on `GET /api/scholarships` (trimmed, 1-200 characters): PostgreSQL English full-text search with `websearch_to_tsquery` over title, scheme name (through the join), description and funding notes. Title and scheme name rank higher. With `sort=relevance`: text rank, then exact field match, then id. `sort=deadline` is unchanged.
- **No index and no migration; the Alembic head is still `470702a0dda2`.** Owner decision: at about 25 records an index gives no benefit, and one PostgreSQL index covers one table, so it could not serve the combined scholarship and scheme text. Revisit with a stored search column, or by searching the two tables in separate paths, if the catalogue grows past a few thousand records.
- The PostgreSQL integration suite now calls the real routes with `TestClient`, including cross-table words ("chevening leadership"), `-word`, ranking, detail 404s, 422s, a tracker read and the blank-cycle duplicate check. Same CI command as before.
- `requirements.txt` now has ranges for `fastapi`, `starlette` and `httpx2` (Starlette 1.10 marks plain `httpx` as deprecated). Verified with FastAPI 0.163.1 and 0.165.0, Starlette 1.10.0, `httpx2` 2.16.2. Re-run the API tests before widening them.
- UI: keyword box, and a detail view at `#/scholarships/{id}` with no router library. Back keeps filters and page.
- Tracker: asks before discarding unsaved edits, uses the Bangkok date for "Overdue", keeps a saved application open when it no longer matches the filters (by clearing them), and the BOM in `Tracker.tsx` is gone. The tracker guard and backend routes are unchanged.
- No scholarship facts or `last_checked` values changed, and the local database was not written to.

Verified locally: one head, database current, `alembic check` clean; 24 importer tests; integration and API suite on a temporary database; all three data files preview as unchanged (12 records); frontend build and lint; a scripted headless Edge click-through (67 checks after the review fixes below) against a temporary database with fake `[TEST]` records. The script was temporary and is not in the repository. On 29 November the owner did a browser walkthrough and reported that everything works; the one visual issue it found, a focus outline box on the detail title, is fixed (the title still receives focus for screen readers).

From the Day 1 list, now done: the "Overdue" date, the blank-cycle test and the discard warning. Still open from it: the other items.

Review fixes before the PR (29 November):

- On a detail view, "Find scholarships" in the top bar returns to the results with filters and page kept. Coming from "My applications" it still shows the page that was left.
- A card and its detail view share the "Add to my tracker" state, so the other one shows "Already in your tracker". This lasts until the page is reloaded.
- A keyword search with no results suggests more specific words.

Known limits:

- A search made only of common words (for example "the") returns nothing.
- A quoted phrase can match across two adjacent fields, such as the end of a title and the start of a scheme name.
- A shared detail link works only on this computer until the catalogue is deployed.

## 29 November 2026 - Day 3: official source pipeline

Branch `feat/source-pipeline`, based on `feat/personal-scholarship-tracker` after PR #3. The PR goes back into that branch. Commands, detection rules and safety rules are in `docs/PIPELINE.md`.

- New Alembic head `b7e4c1a9d2f3` (after `470702a0dda2`): tables `catalogue_sources` and `source_snapshots`, and nullable `scholarships.source_changed_at`. Applied to the local database. The backup taken just before is `scholarship_tracker_before_b7e4c1a9d2f3_20261129_005709.dump` in `C:\Users\s6601\work\backups\` (listed with `pg_restore --list`, not test-restored).
- Commands, from `backend`: `python -m pipeline.sources sync` (`--apply` to save), `python -m pipeline.run` (`--source-id`, `--limit`, `--dry-run`), `python -m pipeline.report`.
- **Decision:** a detected change does not set `review_state` to `needs_review`. It sets `source_changed_at`, the record stays published and the UI shows a notice. `docs/PLAN.md` now says the same.
- Agreed behaviour: the importer clears the mark only when the new `last_checked` is newer than the stored one and on or after the detection day (Bangkok). Same-day snapshots are comparable. A changed or removed URL makes the old source inactive and keeps its history. `data/sources.json` takes only `funding`, `faq` and `other`; the primary source comes from `official_url`. Every record with an official URL gets one, except archived records. `--dry-run` writes nothing.
- Added beyond the brief: a page under 200 characters of visible text is a failure; `run` and `report` exit 1 only when the database cannot be read.
- The fetcher was ported from the restart worktree (`caec967`), which was not modified. The text normaliser is new instead of `html_blocks()`. New dependency: `beautifulsoup4`.
- New API field `source_changed_since_check`. The focus box on the results heading is hidden.
- `data/sources.json` is empty: no extra funding or FAQ pages have been chosen.
- No scholarship facts or `last_checked` values changed. The tracker is untouched.

First real run (29 November, once): `sync --apply` added 12 primary sources. `run` stored 12 snapshots: 5 baseline, 7 failed, 0 changed, 0 records marked.

| Record | Result |
| --- | --- |
| `chevening:thailand:2027-2028` | baseline |
| `mext:research-students:overview` | baseline |
| `daad:stem-masters:2027-2028` | baseline |
| `global-korea:graduate:overview` | baseline |
| `nl-scholarship:bachelor-master:overview` | baseline |
| `erasmus-mundus:ediss:2027-2029` | `robots.txt` timed out |
| `australian-rtp:research-degrees:overview` | `robots.txt` timed out |
| `thai-government:regional-pre-study:fy2570` | HTTP 403 |
| `erasmus-mundus:emai:funding-overview` | HTTP 403 |
| `fulbright:thai-graduate:overview` | page over the 1 MB limit |
| `nus-research:graduate:overview` | HTTP 200 with 0 characters of visible text; cause not determined |
| `clarendon:full-time-graduate:overview` | disallowed by `robots.txt` (a rule, or 401/403 on `robots.txt`; not determined) |

The report also lists all 12 published records as having no deadline, and none unchecked for 90 days or more. The failed sites were not retried or worked around.

Fixes after the first run (29 November, same branch, no migration):

- Size limit raised from 1 MB to a hard cap of 5 MB.
- `robots.txt` has its own 15-second limit, and the stored reason now says which case it was: timeout, 401 or 403 on `robots.txt`, or a matching rule. It is obeyed in every case.
- A page with too little text keeps its first 8 KB of raw HTML under the reason in `source_snapshots.error`.
- `data/sources.json` has a `manual_only` list (URL and reason). `sync` makes those sources inactive and the report lists them apart from failures. Listed: OCSC, UPF (EMAI) and Oxford (Clarendon), because they refused the pipeline. Oxford's refusal was before reasons were recorded, so rule or 401/403 is not known.
- `docs/PLAN.md` is now planned by milestones (this work is M3); goal date 5 December.

Second real run (29 November, once): `sync --apply` made 3 sources inactive. `run` stored 9 snapshots: 5 unchanged, 2 baseline, 0 changed, 2 failed, 0 records marked.

| Record | Result |
| --- | --- |
| `chevening`, `mext`, `daad`, `global-korea`, `nl-scholarship` | unchanged |
| `erasmus-mundus:ediss:2027-2029` | baseline |
| `fulbright:thai-graduate:overview` | baseline |
| `australian-rtp:research-degrees:overview` | `robots.txt` timed out at 15 seconds (2 in a row) |
| `nus-research:graduate:overview` | 212 bytes of HTML loading `_Incapsula_Resource`, a bot-protection check (2 in a row) |

Owner decisions after the second run (29 November):

- NUS joined `manual_only` ("Imperva bot protection blocks automated requests"). `sync --apply` made its source inactive: 8 sources active, 4 manual-only. No further run.
- `australian-rtp` stays active. At 3 failures in a row the report calls it dead, and the owner decides then.

Open items:

- `australian-rtp` has timed out twice; the cause is not known. Check it by hand.
- Unchanged results so far are from runs on the same day. Later runs will show whether any page changes often without real edits.
- A baseline cannot show edits made between a record's `last_checked` and 29 November.
- IPv4 fallback is tested with a fake network, not yet on GitHub's runners.
- M6: schedule the run (see `docs/PIPELINE.md`).

## 29 November 2026 - M4: extraction with evidence

Branch `feat/ai-extraction`, based on `feat/personal-scholarship-tracker` after PR #4. The PR goes back into that branch. How it works is in `docs/EXTRACTION.md`; the brief is `docs/briefs/M4_AI_EXTRACTION.md`.

Owner changes to the brief (29 November):

- All extractors get the record's title and scheme name plus the focused page text. This was recorded as prompt version `v1-title-scheme`; the current version is `v2-date-support` (below).
- The comparison is pattern vs local Gemma. Gemini is optional and prints "Gemini not configured, skipped" unless `GEMINI_API_KEY` and `GEMINI_FREE_TIER_CONFIRMED=true` are set. The real run covers pattern and Ollama only.

Built: `backend/extraction/` (`run` and `review` commands), new Alembic head `c9a1f4e7b2d8` (table `extraction_runs`, including an `input_hash` column the brief did not list, so a corrected title is not served from the cache), no new dependency, extraction tests added to CI.

Applied to the local database on 29 November with the owner's approval. The backup taken just before is `scholarship_tracker_before_c9a1f4e7b2d8_20261129_134230.dump` in `C:\Users\s6601\work\backups\` (listed with `pg_restore --list`, not test-restored).

First real run (29 November, once): `pattern` 7 ok, 11 fields proposed, 11 quotes verified; `gemma4:e4b` 7 ok, 40 fields proposed, 43 quotes verified, 2 rejected, 3 validation rejections, 6.7 s per page, 11,152 tokens in and 2,471 out. `australian-rtp` was skipped (no snapshot). Table fingerprints before and after showed changes only in `alembic_version` and `extraction_runs`. No scholarship facts or `last_checked` values changed. Details are in `docs/EXTRACTION.md`.

Date check, added the same day at the owner's request: `v2-date-support` keeps an opening date or deadline only if its quote states that day, month and year, and `intake_year` only if its quote contains the year. Prompt, input and pattern rules are unchanged, and there is no new migration. Both extractors were run once more; the 14 v1 runs are kept and unchanged. `pattern` still proposed 11 fields. Gemma gave the same answers as under v1 and now has 33 proposals and 7 rejections as not stated in the quote (6 dates, 1 intake year), 7.1 s per page, same tokens. Only `extraction_runs` changed. **The check was designed after seeing these 7 pages, so M5 must not present v2 as tested on unseen data.** After it: 63 extraction tests.

Verified before the first real run: 50 offline extraction tests; PostgreSQL integration suite, migration upgrade/downgrade/upgrade and `alembic check` on a temporary in-memory database; `run` and `review` there on the two fictional fixture pages, with local `gemma4:e4b`. Gemini has never been called.

Known limits:

- The quote check proves a quote is on the page, not that it supports the value. On the hostile fixture Gemma proposed a funding category from a planted sentence. On the real pages, none of the quotes for Gemma's 6 dates under v1 stated the date; v2 rejects them. A stated date can still be the wrong one (`docs/EXTRACTION.md`).
- Only 7 records had page text on 29 November; M5 needs about 15-20 verified records.

## 29 November 2026 - Data sprint: setup and candidates

Branch `data/catalogue-sprint-1`, based on `feat/personal-scholarship-tracker` after PR #5. Brief: `docs/briefs/DATA_SPRINT.md`. Not pushed.

Owner decisions on the plan (29 November):

- Existing records: the owner writes a value, `keep` or `unknown`. A blank changes nothing, and `last_checked` moves only when every field that has a value is answered. New records: blank means unknown.
- The 5 records without a snapshot also get sheets, without extractor hints. OCSC's sheet is one of the first: its call may close on 29 December 2026.
- `seed.py` has no preview: show the code change and the missing schemes, then run after approval.
- No extraction code or rule changes during the sprint, so the new pages stay unseen by `v2-date-support`.

Tests no longer depend on real data (`17c48d5`): the PostgreSQL integration test and the importer adoption test load fictional records from `backend/tests/fixtures/`. The shipped data and sources files are checked for format only, not counts or listed keys. Verified: 28 importer, 61 pipeline and 63 extraction tests, and the integration test on a temporary in-memory PostgreSQL 17 container.

Candidate screening (step 1) is done and **waits for the owner's approval**. No scheme, record or source was added, and the database was not written to. Screening dates are not recorded here on purpose; they are not catalogue values. M5 should mention that the owner saw them in chat before verifying.

| No. | Candidate | Page |
| --- | --- | --- |
| 1 | Hong Kong PhD Fellowship | https://cerg1.ugc.edu.hk/hkpfs/apply.html |
| 2 | Thai government science and technology scholarship, 2570 | https://stscholar.nstda.or.th/ |
| 3 | Gates Cambridge | https://www.gatescambridge.org/apply/timeline |
| 4 | KAUST | https://admissions.kaust.edu.sa/how-to-apply/admission-timelines |
| 5 | CYBERSURE | https://cybersure-master.eu/ |
| 6 | DEAI | https://deai.ulb.be/home/students/admission/ |
| 7 | IPCVai | https://ipcv.eu/ |
| 8 | VISTEC | https://www.vistec.ac.th/ |
| 9 | JEMARO | https://jemaro.ec-nantes.fr/english-version/admission/deadlines |
| 10 | TaiwanICDF | https://www.icdf.org.tw/wSite/np?ctNode=31566&mp=2 |
| 11 | CYBERUS | https://master-cyberus.eu/admission/schedule-and-selection-process |
| 12 | Manaaki New Zealand | https://www.nzscholarships.govt.nz/international-tertiary-students/ |
| 13 | GIST | https://www.gist.ac.kr/iadm/html/sub02/020101.html |
| 14 | IFRoS | https://ifrosmaster.org/ifros-applicants |
| 15 | MAIA | https://maiamaster.org/admission/fees-grants/ |
| 16 | Türkiye Scholarships | https://www.turkiyeburslari.gov.tr/calendar |
| 17 | ADB-Japan Scholarship Program | https://www.adb.org/work-with-us/careers/japan-scholarship-program/institutions |
| 18 | Stipendium Hungaricum | https://stipendiumhungaricum.hu/apply/ |

Recommended: 2 to 14. Second page found for EDISS: https://www.master-ediss.eu/upcoming-application-rounds-ediss-intake-7/

Could not be read while screening: Swedish Institute (HTTP 403), campuschina.org (412), Embassy of Japan in Thailand (403), AIT (403), A*STAR SINGA (old address 404, no current page found), KAIST subpages (connection refused), CyberMACS (525), Australian RTP (timeout). The page reader retried si.se once after the 403 and also requested its front page, against the sprint rule; do not request that site again. UPF, OCSC, Oxford and NUS were not requested.

### Owner decisions after screening (29 November)

- Candidates 1 to 14 approved; 15 to 18 skipped. The owner checks TaiwanICDF's Thai eligibility when filling its sheet.
- NL Scholarship keeps its overview record and key. The EDISS application rounds page is added as an extra source.
- **Incident:** during screening the general web page reader retried si.se after an HTTP 403 and also requested its front page, although it had been told not to. Nothing was obtained or used.
- **Rule from now on:** do not use the general web page reader on any site that has refused once or is manual-only. Use only the pipeline's fetcher, which obeys refusals, or links from search results.
- Added a test: every `manual_only` entry has a reason and a `source_key` that exists in the data files.

### Step 2 started (29 November) - waiting for approval to run `seed.py`

Prepared, not applied: 7 new schemes in `seed.py`, 14 identity-only drafts in `backend/data/scholarships_sprint1.json`, and the EDISS rounds page in `data/sources.json`. Backup before any write: `scholarship_tracker_before_sprint1_20261129_155400.dump` in `C:\Users\s6601\work\backups\` (listed with `pg_restore --list`, not test-restored). The database has not been written to.

Identity details were read with the pipeline's fetcher, without saving to the database. JEMARO and IFRoS call themselves Erasmus Mundus Joint Masters on their front pages; their application pages do not say so for 2027.

The pipeline could not read 4 of the 14, so their titles and cycles rest on screening alone:

- GIST: a `robots.txt` rule disallows the page. This is a refusal; the screening web reader had read it before this was known. Owner to decide: manual-only or drop.
- DEAI and TaiwanICDF: `robots.txt` could not be read (`SSLCertVerificationError`). Certificate checks stay on.
- KAUST: "Compressed responses are not supported."

### Seeded; import preview waiting for approval (29 November)

- Owner approved `seed.py`; it was run (18 schemes, was 11). That is the only database write so far: 12 scholarships, all published, unchanged.
- Import preview of `scholarships_sprint1.json`: 14 insert, 0 adopt, 0 update, 0 unchanged, all drafts. **Not applied.**
- GIST is manual-only (added to `data/sources.json` before the source sync, so it never becomes a source).
- KAUST, DEAI and TaiwanICDF stay active sources so the pipeline records each failure. Certificate errors are never bypassed.
- **Candidate improvement for M6:** safe gzip/deflate support in the pipeline fetcher, with a cap on the decompressed size, so KAUST can be read. No fetcher change during the sprint.
- **Extra rows for every review sheet (step 3), asked for by the owner:**
  - "Open to Thai nationals": yes / no / not stated, with the quote or page section.
  - "English requirement": test and minimum score as stated, or not stated.
  - "Better official page (optional)": the owner can suggest a more specific page, for example for VISTEC and the Thai government science scholarship.
- The catalogue has no column for Thai eligibility or English requirement (`eligibility` and `english` exist only on private applications), so step 4 will not import those two rows. They stay in the sheets unless the owner asks for a schema change.

### Import applied; source sync preview waiting for approval (29 November)

- Owner approved the keys and schemes and asked for consistent cycle labels first. Changed: HKPFS and Gates to `2027-2028`; VISTEC, TaiwanICDF and Manaaki to `2027 intake`. Keys unchanged. Existing records were not edited (DAAD still reads `Winter term 2027/2028`).
- Import applied: 14 inserted, all drafts; the 12 published records are unchanged. A second preview shows 14 unchanged, and the three earlier data files preview with no changes.
- Checks: 28 importer tests and 62 pipeline tests passed; `alembic check` found no new operations; pipeline report ran (its one failing source is the earlier Australian RTP timeout).
- Source sync **preview only**: 14 add (13 new primaries and the EDISS rounds page), 8 unchanged, 0 deactivate; GIST listed as manual-only.
- Owner decision: Thai eligibility and English requirement stay in the sheets for now. Catalogue fields and filters for them are planned as milestone **U1**, after the sprint.

### Sources fetched; waiting for Ollama (29 November)

- Source sync applied (owner approved): 14 added, 22 active sources, 0 deactivated.
- Fetched only the 14 new sources, one at a time through one shared polite fetcher: 11 baselines, 3 failures as expected (KAUST compressed response; DEAI and TaiwanICDF certificate error while reading `robots.txt`). 0 records flagged.
- Pipeline report: 4 failing sources (those 3 and Australian RTP), 5 manual-only.
- Titles and cycles checked against the saved text: **no corrections**. Notes:
  - CYBERUS: name and intake year are not in the saved page; both were confirmed on its front page, read with the pipeline fetcher and not stored.
  - JEMARO and IFRoS: the full name is not in the saved page; confirmed earlier on their front pages.
  - Gates: the saved page says "Gates Cambridge" without the word "Scholarship". Title kept.
  - DEAI, TaiwanICDF, KAUST and GIST have no saved text, so their titles and cycles are unchecked until the owner checks them.
- For the sheets: the Thai science page mixes FY2569 and FY2570 content; CYBERUS's front page and schedule page appear to disagree on whether applications are open yet.
- Next: once the owner has Ollama ready (model `gemma4:e4b`), run `extraction.run` with `pattern` and `ollama` on sources 13, 14, 15, 17, 19, 20, 21, 23, 24, 25 and 26, with `v2-date-support` unchanged. Then step 3 sheets.

### Extraction run and empty review sheets (29 November) - waiting for the owner to fill sheets

- Both extractors ran on the 11 new pages with `v2-date-support` unchanged: all 22 runs succeeded. Proposals that passed the checks: 15 pattern, 64 Ollama (`gemma4:e4b`; 15 more rejected: 11 quotes not found, 4 values not stated in the quote). These are hints, not facts, and nothing was imported from them.
- The 7 existing records use their stored `v2-date-support` runs on the current saved pages.
- `docs/review/sprint1/`: README and 26 empty sheets (17 with a saved copy and hints, 9 without). File names are the `source_key` with `:` replaced by `__`. OCSC and HKPFS are first in the README.
- Hints sit in their own section below the fields to be verified, so the owner can read the page before them. The README records the bias M5 must mention.
- Filling rules are written in each sheet. Sheet-only rows (Thai nationals, English requirement, better official page) are not imported.
- **Next (step 4):** when the owner names filled sheets, read only Verified value, Checked on and the decision; preview, show exact changes, apply after approval. Nothing has been pushed.

## 29 November 2026 - U1: applicant features

Data sprint part 1 was pushed and merged as PR #6, so the "Not pushed" notes above are out of date. U1 is on branch `feat/applicant-fields`, from `feat/personal-scholarship-tracker` after that merge. Brief: `docs/briefs/U1_APPLICANT_FEATURES.md`.

- New Alembic head `d4f8a1c6e2b7` (after `c9a1f4e7b2d8`): nullable `scholarships.open_to_thai`, `eligibility_note`, `english_requirement`, with no default. Applied to the local database on 29 November with the owner's approval. The backup taken just before is `scholarship_tracker_before_d4f8a1c6e2b7_20261129_211029.dump` in `C:\Users\s6601\work\backups\` (listed with `pg_restore --list`, not test-restored). Every data table had the same row count and content before and after. All new values are empty.
- Importer: the three fields are optional; omission preserves, `null` clears, the boolean is strict, limits are 2000 and 500 characters. Recording rules are in `docs/REVIEW_CHECKLIST.md`.
- API: list and detail return the fields and `eligibility_match`. `open_to_thai=true` keeps recorded yes values; `include_unstated_eligibility=true` adds unrecorded ones as unverified; recorded no values never appear under the filter. `open_to_thai=false` means no filter. Relevance order: keyword rank, field match, confirmed eligibility, id.
- `GET /api/scholarships/{id}/deadline.ics` (`backend/deadline_ics.py`, no new dependency). One all-day event; UID from `source_key`. CI runs its new offline tests.
- UI: filter checkboxes, eligibility labels, "Eligibility" section, calendar and Google Calendar links, new intro text (headline unchanged). Long card titles now wrap; they made narrow screens scroll sideways.
- No scholarship facts or `last_checked` values changed. Tracker code is unchanged, and "Add to my tracker" does not copy the new fields.

Owner decisions (29 November):

- Intro wording as approved, which does not claim every record has been checked in this sprint.
- Records marked not open are labelled on cards and on the detail page.
- "Include ... not stated yet" is ticked by default.
- Calendar links are hidden for past deadlines; the `.ics` route still serves any recorded deadline.
- Google Calendar link included.
- "International students" counts as yes only when the page restricts no nationalities; otherwise check, and leave unknown if unsure.
- Review sheets are not changed in U1.

Verified: one head, local database current, `alembic check` clean; migration up, down and up on a temporary PostgreSQL 17 database; 33 importer, 62 pipeline, 63 extraction and 10 calendar tests; PostgreSQL integration and API suite on a temporary database; all four data files preview as unchanged (26 records); frontend build and lint; a scripted headless Edge click-through (38 checks) against a temporary database with fake `[TEST]` records. The script was temporary and is not in the repository.

Open items:

- The owner did a browser walkthrough on 29 November and reported that the filter, labels and eligibility section work.
- Not reported as tried: opening a downloaded `.ics` in a real calendar app, and the Google Calendar link in a signed-in browser. No published record had a deadline, so the catalogue showed no calendar links.
- The extractors do not propose the three new fields.
- Every record is unknown for them until the sprint 2 import, so the filter without "not stated" returns nothing for now.
- The browser tab title is still "frontend".

Next: after U1 is merged, `data/catalogue-sprint-2`. The owner fills copies of the sheets in `C:\Users\s6601\work\my-sheets\` (not the repository copies) and will point to them. Map the Thai row `yes` / `no` / `not stated` to `true` / `false` / omitted, and import the English requirement; then update the "sheet only" wording in `docs/review/sprint1/`.

## 29 November 2026 - Data sprint 2: assistant-checked values (not imported yet)

U1 was merged as PR #7. Branch `data/catalogue-sprint-2`, not pushed.

Owner decision: the owner will not fill review sheets. Claude fills them; records are marked `checked_by`. This replaces the earlier plan to fill copies outside the repository.

Owner decisions on the plan:

- Extra pages on the same official sites may be read with the pipeline fetcher only; stop on a refusal. They are not monitored yet (follow-up: add them to `data/sources.json`).
- A published record is updated only if every value it already has is confirmed or corrected; otherwise it is left unchanged.
- `last_checked` is the day the page was fetched.
- A new `last_checked` on an assistant-checked record is rejected unless `checked_by` is given.
- Spot check before the import. M5 reports agreement with AI-assistant labels, not accuracy.

Built: head `e1b5c9d3a7f4` (nullable `scholarships.checked_by`, `owner` or `assistant`; NULL means owner), importer rules, API field, and the notice on cards and detail pages. **Not applied to the local database**, which is at `d4f8a1c6e2b7`, so this branch's backend, importer and pipeline do not work against it until it is migrated.

Prepared: 26 sheets and the four data files. 18 records filled (11 new, 7 published), all pages fetched on 29 November; 297 quotes confirmed present in the page text. 8 records unread: 5 manual-only, plus Australian RTP (`robots.txt` timeout), DEAI and TaiwanICDF (certificate errors). No new refusal occurred.

Checked: migration up, down and up on a temporary database; 37 importer, 62 pipeline, 63 extraction and 10 calendar tests; PostgreSQL integration suite; build and lint; headless Edge click-through (40 checks, without the tracker button, on spare ports because the owner's dev servers were running). On a temporary copy of the catalogue tables the preview showed 18 updates and nothing else, and a second preview after applying to the copy showed no changes. The copy would have 23 published records (18 assistant, 5 unchanged) and 3 drafts; v1.0 asks for 25.

Open items:

- HKPFS: the recorded deadline is 1 December 2026.
- Pages that disagree: CYBERUS (whether applications are open), EDISS (round labelled intake 6 on one page; self-funded closing 14 or 15 April).
- Judgement calls to check: Thai eligibility yes from "non-EEA" (NL) and from "from wherever you are" (IFRoS, CYBERUS says "anywhere in the world"); KAUST dates are marked tentative by KAUST.
- `docs/review/sprint1/SPOT_CHECK.md` waits for the owner's answers.

Next: after the owner's approval, back up, apply `e1b5c9d3a7f4`, preview, import, and record the spot-check answers.

### Applied and imported (29 November)

- The owner's spot check: 12 values answered, 11 supported, 1 not (DAAD open to Thai nationals). Line B (Global Korea, 3 values) was left as a blank template, so it is not checked. Details are in `docs/review/sprint1/SPOT_CHECK.md`.
- The miss: only the first 95 of 156 lines of the DAAD page were read, and its country drop-down is removed by the pipeline's text extraction. Corrected to yes. A re-check of Thai eligibility changed nothing else.
- `e1b5c9d3a7f4` applied. Backup: `scholarship_tracker_before_e1b5c9d3a7f4_20261129_223652.dump` in `C:\Users\s6601\work\backups\` (listed, not test-restored). The migration changed no row.
- Imported 17 records (11 newly published, 6 updated). Only the `scholarships` table changed. Now 23 published (17 assistant, 6 owner) and 3 drafts. Source sync preview: no changes. No record is flagged as changed.
- **Global Korea was held back**, and skipped by the owner on 30 November (see the audit section below).

Follow-ups found:

- DAAD says "Currently you cannot apply for this programme" near the end of the page. `call_status` is still unknown; the owner decides whether to record `closed`.
- Several long pages were searched by keyword instead of read in full (Global Korea, EDISS, CYBERSURE admission, IFRoS FAQ, Manaaki criteria, KAUST FAQ, Gates FAQ and how-to-apply). Other fields could have misses like the DAAD one.
- Pipeline text drops drop-down lists, so neither the extractors nor change detection see lists kept in them.
- The extra pages behind these values are not monitored.
- M5: the spot check found 1 error in 12 answered values, in a small sample that included only one newly published record.

### Read-completeness audit (29 November; four corrections applied 30 November)

- When the sheets were filled, only 7 of the 17 imported records had all their pages read in full. Not in full: Gates, CYBERSURE, IPCVai, IFRoS, Manaaki, KAUST, Thai science (an old-cycle page not used for values), EDISS, DAAD, and CYBERUS in its page footer (not in the saved text). All unread text has now been read.
- The pipeline's text extraction removes footers, navigation and drop-downs. That hid the CYBERUS admission schedule and the DAAD country list.
- Unknown fields were searched in page text and raw HTML. Not covered: PDFs (including the Thai science announcement), linked pages never fetched, KAUST's entry requirements and one raw KAUST page, and content held only in scripts for the check of already-recorded values.
- No recorded value was found to be wrong. **Applied on 30 November after the owner approved four corrections** (preview, import, preview again unchanged; only these four rows changed):
  1. CYBERSURE eligibility note: applicants outside the EU/EEA must submit final degree documents by the application deadline.
  2. CYBERUS: `application_opens` 2026-12-01, `call_status` upcoming, new deadline note. From 1 December `call_status` upcoming is out of date and needs a new check.
  3. DAAD: `call_status` closed.
  4. KAUST eligibility note: minimum GPA 3.0.
  - Backup before the import: `scholarship_tracker_before_audit_corrections_20261130_002804.dump` in the backups folder outside the repository (listed, not test-restored).
- **Applied later on 30 November**, after a second approval: CYBERSURE tuition-only partial scholarships; EDISS other scholarship types and graduation before August 2027; IPCVai Cambridge CAE/CPE (B or C).
- Global Korea: **skipped by the owner on 30 November.** Not imported; its record in `data/reviewed_global_2026-11-18.json` is back to the base branch's version, so that file matches the database again. The sheet keeps the unconfirmed proposals, marked as such.

### To do

- Done on 1 December: the CYBERUS `call_status` re-check (see the last section of this file).

## 30 November 2026 - M6: deployment code (nothing pushed or hosted yet)

PR #8 was merged. Branch `feat/deploy`, from `feat/personal-scholarship-tracker` after that merge. Brief: `docs/briefs/M6_DEPLOY.md`. How it works and the go-live steps: `docs/DEPLOY.md`. No migration; the head is still `e1b5c9d3a7f4`.

Owner decisions on the plan:

- A frontend setting `VITE_APP_MODE=public` beside `VITE_API_BASE`.
- Neon, Render and Vercel. If one asks for a card or a paid plan, stop.
- Render's health check uses `/health` only.
- GIST is the only draft loaded online.
- Four small additions: "server is waking up" message, real tab title, lint in CI, no database name in the public `/health/db`.
- Actions logs are public: the workflow and scripts must never print the connection string, host, user or password, even on errors, with a test for it.
- The CYBERUS re-check is its own small task during go-live, after 1 December.

Built:

- `APP_MODE` (`settings.py`): public mode never imports the tracker routes, GET-only CORS for `FRONTEND_ORIGIN`, `DATABASE_URL` with SSL. Local mode refuses a database on another computer. `backend/Dockerfile`.
- Public frontend: "Save to my list" and "My list" in localStorage (source_key, title, status, note), strict export and import. The tracker code is not in the public bundle.
- Pipeline: snapshot text stored only when the hash changes; gzip and deflate with the 5 MB cap after decompression.
- `deploy/safe_run.py` (keeps the address out of output), `deploy/load_catalogue.py`, `deploy/roles.sql`, `scripts/online_catalogue.ps1`, `.github/workflows/page-checks.yml`. `run_import` can now create missing schemes in the same transaction.

Open items and go-live tasks:

- Go-live, in order: PR into the base branch; Neon (migrate, roles, load, GitHub secret); PR into `main`; Render; Vercel; run the workflow by hand; check the live site; docs PR with the live addresses. Ask before every push and every hosted step.
- **CYBERUS:** re-check `call_status` after 1 December on the official page, as its own task, then import and load it online.
- HKPFS closes on 1 December 2026.
- v1.0 asks for 25 published records; there are 23.
- Free-tier points not confirmed on the pages read are listed in `docs/DEPLOY.md`.
- GitHub's runners have not been tried: sites may refuse them, and IPv4 fallback is still untested there.
- A public build made without `VITE_APP_MODE` outside Vercel would show the local screens (their API calls would fail).
- **Follow-up, not fixed (owner decision, 30 November): possible tracker timing bug.** In the headless local click-through, ticking or unticking "Show archived" right after "Restore", before the request had finished, left the restored application out of the list shown. It passed once the script waited. Likely cause, from reading `Tracker.tsx` and not reproduced on its own: `updateArchive` reloads with the filter values from when the button was clicked, so that late reload can replace the newer view. `Tracker.tsx` is unchanged on `feat/deploy`.

### Go-live so far (30 November)

This replaces "nothing pushed or hosted yet" above.

- PR #9 (into the base branch), PR #10 (base into `main`) and PR #11 (output filter fix, into `main`) are merged by the owner. The base branch does not have PR #11 yet; bring it up to date with the final docs PR.
- Neon (Singapore) is migrated to `e1b5c9d3a7f4`, with the two roles created by the owner and checked (no administrator powers). Loaded: 24 records (23 published and the GIST draft), 20 sources, no tracker data.
- GitHub secret `DATABASE_URL_WRITER` is set. The first hand-run failed because the secret was not a usable address; nothing was written and the log held no connection details.
- Second hand-run (30 November, run 46449881773): 19 baseline, 0 changed, 1 failed (Australian RTP, `robots.txt` timeout), 0 records flagged. A scan of its log found no connection details.
- Still to do: Render, Vercel (then correct `FRONTEND_ORIGIN`), check the live site, final docs PR with the live addresses. CYBERUS re-check from 1 December as its own task, then load it online with `-Step load`.
- On the owner's PC use `powershell.exe`: an empty file `C:\Windows\System32\powershell` shadows the bare name.

## 1 December 2026 - API host changed to Vercel

Render asked for a card even on its Free instance, so nothing was created there. Options were checked on official pages (Hugging Face Docker Spaces need a paid plan and block port 5432). The owner approved Vercel for the API; they already have a Hobby account opened without a card.

Branch `feat/vercel-api`, from `main`, which also carries the docs commits from `docs/deploy-golive`:

- `backend/vercel.json` (Singapore, `main` only, tests excluded), `frontend/vercel.json` (`main` only), `backend/.python-version` 3.12.
- On Vercel (`VERCEL` set) the code uses no local connection pool and no prepared statements, for Neon's pooled address. Local and Docker connections are unchanged.
- CI runs the backend tests on 3.11 and 3.12. The wake-up messages no longer promise "about a minute".
- Not proven until the first deploy: that Vercel finds `app` in `main.py` (it is built by `create_app`), and that the `functions` and `git` settings behave as the docs suggest.

## 1 December 2026 - CYBERUS re-check

Branch `data/cyberus-recheck`, from `main`. All six official pages behind the record were fetched with the pipeline's fetcher at 04:45 Central European time and read in full, including header and footer. The 24 earlier quotes were still on their pages. The application platform was not checked.

Owner approved, and applied to the local database: `call_status` `open`, `last_checked` 2026-12-01 (`checked_by` assistant), a new deadline note, and two additions to the eligibility note (unfinished degrees are conditional; former Erasmus Mundus Joint Master scholarship holders cannot get one). Backup before the import: `scholarship_tracker_before_cyberus_recheck_20261201_151145.dump` in the backups folder outside the repository (listed, not test-restored). Only that row changed, and all four data files then previewed as unchanged.

**Not yet loaded into the online database.** Run `-Step load` with the writer string; expected: 1 update, 23 unchanged.

## 1 December 2026 - M6 live

Merged by the owner: PR #12 (API on Vercel) and PR #13 (CYBERUS). `docs/DEPLOY.md` has the setup.

- Site: https://scholarship-tracker-m2mx.vercel.app. API: https://scholarship-tracker-gamma.vercel.app (the owner imported both; FastAPI was detected from `main.py`).
- API check, read-only and signed out: `/health`, `/health/db` through the pooled reader, 23 records matching the local ones (apart from CYBERUS, not yet loaded online, and list order in two records), tracker routes 404, browser access for the site's address only, every response from `sin1`.
- Live site in headless Edge: 27 checks passed (search, filters, detail, calendar links, My list with reload, export and import, 375 px width, GET requests only, no console errors).
- Not tried: a real phone, a calendar file in a calendar app, a first visit after a long quiet period.

Open:

- **M6 is not done until a scheduled page check succeeds.** None had started by 18:30 Bangkok on 1 December (due 08:23). Check on 2 December.
- Done: the owner loaded the CYBERUS change into the online database on 1 December (`SAVED: 0 insert, 0 adopt, 1 update, 23 unchanged`).
- **HKPFS:** the recorded note puts the Initial Application at noon Hong Kong time on 1 December, yet the record still says `call_status` open. Re-check the official page, as its own small task.
- The base branch `feat/personal-scholarship-tracker` is behind `main` (PRs #11 to #13).
- Render was connected to the repository on GitHub and holds no service; the owner can remove its access.
- `README.md` is still empty (M7).

## 1 December 2026 - Easy catalogue (UX)

Branch `feat/easy-catalogue`, from `main`, which also carries the two docs commits of `docs/m6-live`. Brief: `docs/briefs/UX_EASY.md`. The owner reviewed the screenshots on 1 December and approved the push and a PR into `main`; merging is the owner's step. Frontend only; no backend, data or migration change.

Built:

- Compact result cards (title, scheme, chips, save star). The whole card opens the detail page. In local mode the star adds to the tracker, then opens that application; it never deletes.
- Status in plain words from the recorded dates and call status (`statusOf` in `frontend/src/catalogueData.ts`). "Open" is said only when the call is recorded open, or today lies between a recorded opening date and deadline.
- Best-first order in the browser over every matching record, because the API's `sort=deadline` does not know about call status.
- Quick filter chips, search, field selector and a closed "More filters" panel, all applying at once and kept in the page address (`filters.ts`).
- Detail page: status and actions first, then When, Can I apply?, Funding, Where and what, Source. My list uses the same card, sorted by deadline.
- Fixed: repeated intake year, and a scheme name that repeats the title.

Owner decisions (1 December):

- Unstated Thai eligibility is included only when ticked under "More filters". This replaces the U1 decision that it was ticked by default.
- Master's and PhD chips are one at a time (the API takes one degree).
- The sort menu and the 30 and 90 day options are gone; keyword results use best-first order too.
- Records with unrecorded fields stay included with a field filter, labelled "Field not confirmed".
- "Official page changed", "Field not confirmed" and "Thai eligibility not confirmed" stay on cards.

Verified: build and lint; a public build holds no tracker routes; 37 importer, 69 pipeline, 63 extraction, 10 calendar, 29 deploy tests and the PostgreSQL integration test. Scripted headless Edge click-through on a temporary database with fake `[TEST]` records: 91 checks in public mode, 17 in local mode. Layout also measured with the repository's data files loaded into the temporary database: 6 full cards at 1366x768 and 3 at 375x812 (2 at 375x667). The scripts were temporary and are not in the repository.

Not tried: a real phone, a screen reader, Firefox or Safari; "Show more" above 50 records; the load-error and retry screens; a full list or blocked storage on the card star.

Known limits:

- The status uses dates only, so a deadline earlier in the day still reads "Closes today".
- Every matching record is loaded at once; revisit if the catalogue grows past a few hundred.

Open: the HKPFS re-check (owner: 2 December) and the first scheduled page check (M6).

## 2 December 2026 - M6 done

Branch `docs/m6-done`, from `main`. Docs only.

- **M6 is done.** The first scheduled page check succeeded: run 46704314734, started 00:32 Bangkok on 2 December, about 16 hours after its 1 December time. 20 sources: 16 unchanged, 1 baseline, 1 changed, 2 failed, 1 record flagged. A scan of its log found no connection details. The run due at 08:23 on 2 December had not started by 13:16.
- PR #14 (easy catalogue) is merged. The live site serves the new screens; the API answered `/health` and `/health/db` and returns 23 records.

Open, from that run (nothing done about them yet):

- **KAUST** (`kaust:graduate:fall-2027`): the official page changed. The online record shows "Official page changed". Re-check it as its own small task.
- **DAAD**: `robots.txt` answered HTTP 403 to GitHub's runner, so the page was not requested. Do not read this site with any other tool. Owner to decide whether it joins `manual_only`; until then the daily run asks for `robots.txt` again.
- **Australian RTP**: `robots.txt` timed out again (2 in a row online). At 3 the report calls it dead and the owner decides.

HKPFS re-check (read-only so far):

- `apply.html`, `index.html` and `news.html` on cerg1.ugc.edu.hk were fetched with the pipeline's fetcher on 2 December at 14:16-14:17 Hong Kong time and read in full. They still give 1 December 2026 for both steps (noon, then 11:59pm Hong Kong time) and show no extension. No page says in words that the call is closed. The application system, the guidance PDF, the institutions page and the universities' own pages were not read.
- Proposed, **waiting for the owner's approval and not applied**: `call_status` `closed`, `last_checked` 2026-12-02, and a sentence in `deadline_note` that both dates have passed.

## 2 December 2026 - Re-checks after the first scheduled run

Branch `data/dec2-recheck`, from `main`. Owner approved the HKPFS change and the DAAD listing, and asked for a KAUST re-check.

- HKPFS: `call_status` closed, `last_checked` 2026-12-02, a sentence in `deadline_note`. "Closed" follows from the stated times; no page says it.
- KAUST: the four pages behind the record were read in full with the pipeline's fetcher; all 17 quotes are still there and no value changed. Only `last_checked` becomes 2026-12-02, which also clears the online "page changed" mark on load. What changed on the page is not known: the earlier copy is only in the online database.
- DAAD: added to `manual_only` (`robots.txt` answered 403 to the scheduled run). Do not request or read this site.
- Backup before any write: `scholarship_tracker_before_dec2_recheck_20261202_062829.dump` in `C:\Users\s6601\work\backups\` (listed, not test-restored; the time in the name is UTC).
- Preview: 2 updates, every other record unchanged; 1 source to deactivate. **Applied to the local database on 2 December** after the owner's "apply": only those two scholarship rows and DAAD's source row changed, and every preview is then clean. PR #16 is merged and the owner ran `-Step load` the same day; the owner reports both previews as expected (2 updates and 22 unchanged, then 1 deactivation). Checked afterwards on the public API: HKPFS closed, no record flagged as changed, and all 23 records match the data files (EDISS countries in another order). The source list is not visible there; the next scheduled run should list DAAD as manual-only.

## 2 December 2026 - M5 evaluation

Branch `feat/evaluation`, from `main`. Brief: `docs/briefs/M5_EVALUATION.md`. Report: `docs/EVALUATION.md`, approved by the owner on 2 December. No migration, no model call, no catalogue change.

Owner decisions on the plan:

- Reference values and the labeller's quotes are frozen from commit `0f6fb17` (30 November) in `backend/evaluation/reference.json`.
- Lists must match exactly, as sets.
- v1 on the 11 later pages is rebuilt from what the v2 date check refused; checked against the stored v1 runs on the first 7 pages (identical in 14 of 14).
- An extra coverage figure counts only values whose quote was in the extractor's input.
- The report says that one assistant wrote the labels, the date check and the evaluation.

Built: `backend/evaluation/` (`freeze_reference`, `run_eval`), 13 offline tests with a CI step, charts drawn as SVG without a plotting library. `run_eval` reads the database in a read-only transaction and ignores runs started from 1 December on, so new runs do not move this report. Its catalogue section follows the records on the day it is run.

Headline (16 assistant-labelled records, 84 recorded values): Gemma matched 54, the pattern rules 19; precision 54/79 and 19/23. On the 11 later pages the date check removed 4 Gemma values, 3 of which matched. These are agreement with an AI reference, not accuracy.

Corrections to the brief, found while building: the spot check has 12 answered values with 1 wrong (not 15), and only one owner-checked record (Global Korea) has a saved page.

Verified: 37 importer, 69 pipeline, 63 extraction, 10 calendar, 29 deploy and 13 evaluation tests, the PostgreSQL integration test on a temporary database, frontend lint and build.

Next, only if the owner wants it, as a separate small step after this report's PR: propose a v3 date check that accepts forms such as "November 16th. 2026" and Thai Buddhist-era years (B.E. 2570 = 2027; owner decision), and still refuses ambiguous ones such as 12.01.2027. Freeze it with tests **before data batch 2**, add to `docs/EVALUATION.md` that v3 will be measured on batch 2's new pages as an unseen test, and **do not re-score the current 18 pages with v3**.

## 2 December 2026 - v3 date check, frozen

Branch `feat/date-check-v3`, from `main` after PR #17. Owner approved the proposal, including Thai month names, abbreviations and digits. Details: `docs/EXTRACTION.md`.

- Tests were written and committed first (`b5173be`), then the check (**freeze commit `4850403`**). Merge with a merge commit, not a squash, so these hashes stay.
- New `extraction/support_v3.py` (in use), `PROMPT_VERSION` `v3-date-formats`. `extraction/support.py` is v2, unchanged. `extraction/compare.py` gives what v2 would have kept from a stored v3 run.
- Prompt, input and pattern rules unchanged. No model call, no extraction run, no database write, no migration.
- `docs/EVALUATION.md` gained a note (through `run_eval.py`); its numbers are unchanged. v3 was **not** run on the 18 scored pages and must not be.
- No page of data batch 2 had been opened when it was frozen. **Do not change `support_v3.py` before batch 2 is measured.** For batch 2 run `extraction.run --source-id N` per new source.
- Verified: 37 importer, 69 pipeline, 87 extraction, 10 calendar, 29 deploy and 13 evaluation tests, and the PostgreSQL integration test on a temporary database.

## 2 December 2026 - Importer refuses Thai-era years

Branch `fix/importer-buddhist-years`, from `main` after PR #17. Owner approved as a small separate fix.

- `application_opens` and `application_deadline` now need a year from 1900 to 2200, as `intake_year` already did. Before this, `2569-07-07` was accepted.
- For 2500 to 2699 the message says it looks like a Thai Buddhist-era year and gives the Gregorian year. `last_checked` was already refused as a future date.
- Not changed: the private tracker's own date inputs.
- The same validation runs inside extraction, so a model's unconverted Thai date is now refused as an invalid value. v3 (PR #18) is merged; merge this before data batch 2 is extracted.
- Verified: 39 importer, 69 pipeline, 63 extraction, 10 calendar, 29 deploy and 13 evaluation tests, the PostgreSQL integration test on a temporary database, and all four data files preview as unchanged. No database write.
- After merging `main` with v3: 39 importer, 69 pipeline, 87 extraction, 10 calendar, 29 deploy and 13 evaluation tests and the integration test pass.

## 2 December 2026 - README

Branch `docs/readme`. The owner asked for a resume-ready README, approved it with new Software Engineer and AI Engineer headlines, and confirmed the sentences on how it was built and the 1–2 cards per screen.

- `README.md` written; screenshot of the live site in `docs/images/live-catalogue.png` (taken 2 December); the Vite template `frontend/README.md` deleted. Setup steps were run from a fresh clone, with a throwaway database in place of the `docker compose` step.
- GitHub description, topics and website set to the live site.
- Windows paths in the docs are left as they are, by owner decision.
- The README's numbers are dated: records (23), test count (200+), evaluation figures. Update them when they change.
- v3 (PR #18) and the importer's Thai-year fix (PR #19) are merged; `4850403` is on `main`.
- M7 still open: demo video, CV bullets, `v1.0.0` tag.

## 2 December 2026 - README diagram on GitHub

Branch `docs/fix-readme-diagram`. The owner saw "Unable to render rich display" on GitHub. Labelled edges now use the pipe syntax and chained edges are one per line.

- The new diagram renders on mermaid.live, and so did the old one, so the cause is not established. GitHub served an error page once during the check (its status page reported no incident).
- Not verified on GitHub: its diagram frame does not draw in headless Edge. The owner checks the branch's README. If it still fails, ask for the error text; a fallback is to commit the diagram as an image.

