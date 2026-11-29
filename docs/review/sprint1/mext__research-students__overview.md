# MEXT Research Students Scholarship

- Key: `mext:research-students:overview`
- Scheme: Japanese Government (MEXT)
- In the catalogue now: published, last checked 2026-11-18
- Official page: https://www.studyinjapan.go.jp/en/planning/scholarships/mext-scholarships/
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- No dated page was found. The Embassy of Japan in Thailand refused an automated request (HTTP 403); check its site in your browser.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | MEXT Research Students Scholarship |  |
| `cycle` | Programme overview - current call unverified |  |
| `countries` | JP |  |
| `degree_levels` | master, phd |  |
| `fields_of_study` | (empty) |  |
| `funding_category` | full |  |
| `funding_notes` | The official overview lists tuition exemption, a monthly stipend and round-trip airfare. Amounts and conditions depend on the route and current guidelines; check which costs are covered for your award. |  |
| `intake_year` | (empty) |  |
| `application_opens` | (empty) |  |
| `application_deadline` | (empty) |  |
| `deadline_note` | (empty) |  |
| `call_status` | unknown |  |
| `description` | Graduate research route, including master's and doctoral study. The official overview says applicants must be under 35 and eligible for graduate admission. Embassy and university routes have different requirements; check the latest guidelines and your local Japanese embassy or university. |  |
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

### Saved page of 2026-11-29: https://www.studyinjapan.go.jp/en/planning/scholarships/mext-scholarships/

**pattern** (rules, v2-date-support; saw only part of the page):
- `countries`: `["JP"]`, from `Planning to Study in Japan`

**ollama** (gemma4:e4b, v2-date-support; saw only part of the page):
- `funding_category`: `partial`, from `Scholarship | ¥143,000～145,000 per month`
- `degree_levels`: `["master", "phd"]`, from `Level of studies | Graduate school level`
