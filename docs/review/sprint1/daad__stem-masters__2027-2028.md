# DAAD Study Scholarships for STEM Disciplines

- Key: `daad:stem-masters:2027-2028`
- Scheme: DAAD
- In the catalogue now: published, last checked 2026-11-18
- Official page: https://www2.daad.de/deutschland/stipendium/datenbank/en/21148-scholarship-database?detail=57742130
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- The deadline sits under a tab that the pipeline does not load. Open the tab in your browser.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | DAAD Study Scholarships for STEM Disciplines |  |
| `cycle` | Winter term 2027/2028 |  |
| `countries` | DE |  |
| `degree_levels` | master |  |
| `fields_of_study` | computer-science, engineering, mathematics, natural-sciences |  |
| `funding_category` | partial |  |
| `funding_notes` | The listed award includes a monthly stipend, insurance, study allowance and a travel allowance on application. DAAD does not pay tuition fees and requires a tuition-free programme; other costs may remain. Check the current announcement for exact terms. |  |
| `intake_year` | 2027 |  |
| `application_opens` | (empty) |  |
| `application_deadline` | (empty) |  |
| `deadline_note` | (empty) |  |
| `call_status` | unknown |  |
| `description` | For high-achieving applicants from eligible developing and emerging countries pursuing a full-time, on-campus STEM master's in Germany. A recognised first degree is required; applicants who already hold a master's at the deadline are ineligible. Check country eligibility and language requirements with DAAD. |  |
| Open to Thai nationals | (sheet only) |  |
| English requirement | (sheet only) |  |
| Better official page (optional) | (sheet only) |  |

**Checked on (YYYY-MM-DD):**

**URL verified from:**

**Decision (write publish or hold):**

**My notes:**

## How to write values

- This record already exists. In **Verified value** write a new value, `keep` (the current value is right) or `unknown` (the page does not support it; the value is cleared).
- A blank changes nothing. `last_checked` moves only when every field that has a current value is answered.
- Without `publish` in the decision line, the record stays published and nothing is imported.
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

### Saved page of 2026-11-29: https://www2.daad.de/deutschland/stipendium/datenbank/en/21148-scholarship-database?detail=57742130

**pattern** (rules, v2-date-support; saw only part of the page):
- `degree_levels`: `["bachelor", "master"]`, from `The legal and subject-specific admission requirements for a Master's degree programme in Germany must be fulfilled. Please note that Master's programmes at German universities are generally consecutive. This means that the Master's programme builds on the Bachelor's programme.`
- `countries`: `["DE"]`, from `You can apply if you have completed your studies with a first degree recognised in Germany (e.g. Bachelor's degree) by the application deadline at the latest.`
- `intake_year`: `2027`, from `Funding must begin in 2027. The scholarship usually begins on 1 October 2027, or earlier if you take a German language course prior to the study programme.`

**ollama** (gemma4:e4b, v2-date-support; saw only part of the page):
- `deadline_note`: `The DAAD portal closes at 24.00 hrs. (CET or CEST) on the last application day.`, from `The DAAD portal closes at 24.00 hrs. (CET or CEST) on the last application day.`
- `funding_category`: `full`, from `Funding is available for a complete Master's degree (full-time, on-campus) at a state or state-recognised university in Germany in the STEM subjects of mathematics, computer science, natural sciences and engineering.`
- `degree_levels`: `["master"]`, from `The scholarship programme is aimed at high-achieving students from developing and emerging countries who would like to complete a Master’s degree in the STEM subjects at a German university.`
- `countries`: `["DE"]`, from `Funding is available for a complete Master's degree (full-time, on-campus) at a state or state-recognised university in Germany in the STEM subjects of mathematics, computer science, natural sciences and engineering.`
- `intake_year`: `2027`, from `Funding must begin in 2027.`
- `call_status`: `closed`, from `Currently you cannot apply for this programme.`
