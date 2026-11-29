# EDISS - Erasmus Mundus scholarship

- Key: `erasmus-mundus:ediss:2027-2029`
- Scheme: Erasmus Mundus
- In the catalogue now: published, last checked 2026-11-17
- Official page: https://www.master-ediss.eu/scholarship/
- Extra official page: https://www.master-ediss.eu/upcoming-application-rounds-ediss-intake-7/
- Saved copy: 2026-11-29, 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- There are two saved pages. The rounds page lists several application rounds; say in `deadline_note` which round your date belongs to.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | EDISS - Erasmus Mundus scholarship |  |
| `cycle` | 2027-2029 |  |
| `countries` | FI, SE, IT, ES |  |
| `degree_levels` | master |  |
| `fields_of_study` | ai, data-science, software-engineering |  |
| `funding_category` | full |  |
| `funding_notes` | Erasmus Mundus route: participation-cost waiver, insurance and EUR 1,400/month for up to 24 months. Competitive selection. |  |
| `intake_year` | 2027 |  |
| `application_opens` | (empty) |  |
| `application_deadline` | (empty) |  |
| `deadline_note` | (empty) |  |
| `call_status` | unknown |  |
| `description` | Data science and machine learning integrated with software engineering. Consortium study locations depend on the selected mobility route. |  |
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

### Saved page of 2026-11-29: https://www.master-ediss.eu/scholarship/

**pattern** (rules, v2-date-support; saw only part of the page):
- no proposal passed the checks

**ollama** (gemma4:e4b, v2-date-support; saw only part of the page):
- `funding_category`: `full`, from `The EMJM scholarship includes a waiver of the participation costs, a monthly contribution to subsistence costs (1400€ per month) and health insurance coverage.`
- `degree_levels`: `["master"]`, from `Erasmus Mundus scholarships – Available to EDISS intake 6&7 students`
- `intake_year`: `2027`, from `For the next application period (EDISS intake 7 students, academic years 2027-29, studies starting in August 2027), several EMJM scholarships will be available.`
- `call_status`: `upcoming`, from `For the next application period (EDISS intake 7 students, academic years 2027-29, studies starting in August 2027), several EMJM scholarships will be available.`

### Saved page of 2026-11-29: https://www.master-ediss.eu/upcoming-application-rounds-ediss-intake-7/

**pattern** (rules, v2-date-support):
- `intake_year`: `2027`, from `The application rounds for our 7th INTAKE (academic years 2027-29, studies starting in August 2027) are the following:`

**ollama** (gemma4:e4b, v2-date-support):
- `application_opens`: `2026-11-16`, from `Opening on 16.11.2026 at 8:00 am Helsinki time`
- `deadline_note`: `at 3:00 pm Helsinki time`, from `and closing on 12.01.2027 at 3:00 pm Helsinki time.`
- `funding_category`: `full`, from `1. Round for Erasmus Mundus and EDISS Scholarship applications`
- `degree_levels`: `["master"]`, from `Admission: https://www.master-ediss.eu/admission/`
- `intake_year`: `2027`, from `The application rounds for our 7th INTAKE (academic years 2027-29, studies starting in August 2027) are the following:`
- `call_status`: `open`, from `Opening on 16.11.2026 at 8:00 am Helsinki time`
