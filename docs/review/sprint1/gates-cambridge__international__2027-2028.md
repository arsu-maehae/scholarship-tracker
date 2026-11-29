# Gates Cambridge Scholarship

- Key: `gates-cambridge:international:2027-2028`
- Scheme: Gates Cambridge
- In the catalogue now: draft, never checked
- Official page: https://www.gatescambridge.org/apply/timeline/
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- The page lists more than one round. Record the one that applies to an applicant from Thailand.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | Gates Cambridge Scholarship |  |
| `cycle` | 2027-2028 |  |
| `countries` | (empty) |  |
| `degree_levels` | (empty) |  |
| `fields_of_study` | (empty) |  |
| `funding_category` | unknown |  |
| `funding_notes` | (empty) |  |
| `intake_year` | (empty) |  |
| `application_opens` | (empty) |  |
| `application_deadline` | (empty) |  |
| `deadline_note` | (empty) |  |
| `call_status` | unknown |  |
| `description` | (empty) |  |
| Open to Thai nationals | (sheet only) |  |
| English requirement | (sheet only) |  |
| Better official page (optional) | (sheet only) |  |

**Checked on (YYYY-MM-DD):**

**URL verified from:**

**Decision (write publish or hold):**

**My notes:**

## How to write values

- This is a new draft. A blank means unknown. For title and cycle, a blank keeps what is shown.
- The record is published only if you write `publish`.
- `countries`: study destination as two-letter codes, for example `GB, JP`. Not your nationality.
- `degree_levels`: `bachelor`, `master`, `phd`, `master_phd`.
- `fields_of_study`: lower-case tags with hyphens. Already used: `ai`, `computer-science`, `cybersecurity`, `data-science`, `engineering`, `mathematics`, `natural-sciences`, `robotics`, `software-engineering`.
- `funding_category`: `full`, `tuition_only`, `partial`, `unknown`.
- `intake_year`: a year, for example `2027`.
- `application_opens`, `application_deadline`: `YYYY-MM-DD`, only when the page gives the full date. Use the Gregorian year (B.E. 2569 is 2026).
- Several rounds or per-institution dates: put the one that applies to you in the date field and describe the rest in `deadline_note`. If no single date applies, write `unknown` and explain there.
- `call_status`: `open`, `upcoming`, `closed`, `unknown`, as on the day you check.
- `funding_notes`, `deadline_note`, `description`: short plain text in your own words.
- Open to Thai nationals: `yes`, `no` or `not stated`, with the quote or the page section.
- English requirement: test and minimum score as the page states them, or `not stated`.
- The last three rows stay in this sheet; the catalogue has no columns for them.
- Do not type the `|` character inside a cell.

## Extractor hints

**These are proposals from software, not facts.** Verify on the page first if you can. Only proposals that passed the quote checks are listed, and a check passing does not make a proposal right. No proposal does not mean the page is silent.

### Saved page of 2026-11-29: https://www.gatescambridge.org/apply/timeline/

**pattern** (rules, v2-date-support):
- `application_opens`: `2026-09-11`, from `Applications open | 11th September 2026`

**ollama** (gemma4:e4b, v2-date-support):
- `application_opens`: `2026-09-11`, from `Applications open | 11th September 2026`
- `application_deadline`: `2026-10-14`, from `Application deadline | Wednesday 14th October 2026 (Full application must be submitted by 11:59pm UK time on the date given)`
- `deadline_note`: `Full application must be submitted by 11:59pm UK time on the date given`, from `Application deadline | Wednesday 14th October 2026 (Full application must be submitted by 11:59pm UK time on the date given)`
- `funding_category`: `full`, from `Gates Cambridge manages two selection rounds each year; full details are below.`
- `degree_levels`: `["phd"]`, from `In particular, the PhD in Law and MLitt often have an earlier Course Application Deadline, so please check carefully.`
- `countries`: `["GB"]`, from `Applications for entry in the academic year 2027/8 are now open.`
- `intake_year`: `2027`, from `Applications for entry in the academic year 2027/8 are now open.`
- `call_status`: `open`, from `Applications for entry in the academic year 2027/8 are now open.`
