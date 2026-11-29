# Chevening Thailand Scholarship

- Key: `chevening:thailand:2027-2028`
- Scheme: Chevening
- In the catalogue now: published, last checked 2026-11-17
- Official page: https://www.chevening.org/scholarship/thailand/
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- When screened, the page gave months only. A month is not a date.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | Chevening Thailand Scholarship |  |
| `cycle` | 2027-2028 |  |
| `countries` | GB |  |
| `degree_levels` | master |  |
| `fields_of_study` | (empty) |  |
| `funding_category` | full |  |
| `funding_notes` | Tuition and living support, approved travel, visa and specified allowances. Individual award terms apply. The Thailand page marks the 2027-2028 application round closed. Broad course coverage; field tags are not exhaustively indexed. Funding source: https://www.chevening.org/faqs/what-does-a-chevening-scholarship-cover/ |  |
| `intake_year` | 2027 |  |
| `application_opens` | (empty) |  |
| `application_deadline` | (empty) |  |
| `deadline_note` | (empty) |  |
| `call_status` | closed |  |
| `description` | For Thai applicants pursuing eligible one-year taught master's courses in the UK. This is a scheme-level opportunity, not a particular university course. Check the current eligibility and course rules. |  |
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

### Saved page of 2026-11-29: https://www.chevening.org/scholarship/thailand/

**pattern** (rules, v2-date-support):
- `degree_levels`: `["master"]`, from `Research master's courses`
- `countries`: `["GB"]`, from `Look for eligible one-year taught master's courses in the UK.`
- `call_status`: `closed`, from `Applications are closed`

**ollama** (gemma4:e4b, v2-date-support):
- `funding_category`: `full`, from `we offer exceptional future leaders the opportunity to further their education in the UK`
- `degree_levels`: `["master"]`, from `Look for eligible one-year taught master's courses in the UK.`
- `countries`: `["GB"]`, from `Learn in the UK, lead at home, shape the world.`
- `intake_year`: `2027`, from `Applications for 2027-2028 Chevening Scholarships are now closed.`
- `call_status`: `closed`, from `Applications for 2027-2028 Chevening Scholarships are now closed.`
