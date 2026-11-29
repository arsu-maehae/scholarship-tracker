# NL Scholarship

- Key: `nl-scholarship:bachelor-master:overview`
- Scheme: NL Scholarship
- In the catalogue now: published, last checked 2026-11-18
- Official page: https://www.studyinnl.org/finances/nl-scholarship
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- Deadlines depend on the institution.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | NL Scholarship |  |
| `cycle` | Programme overview - institution calls vary |  |
| `countries` | NL |  |
| `degree_levels` | bachelor, master |  |
| `fields_of_study` | (empty) |  |
| `funding_category` | partial |  |
| `funding_notes` | The official overview states a EUR 5,000 award in the first year and says it is not a full-tuition scholarship. Check the institution's specific terms and remaining costs. |  |
| `intake_year` | (empty) |  |
| `application_opens` | (empty) |  |
| `application_deadline` | (empty) |  |
| `deadline_note` | (empty) |  |
| `call_status` | unknown |  |
| `description` | For applicants with non-EEA nationality applying to a full-time bachelor's or master's programme at a participating Dutch institution. Applicants must meet that institution's requirements and must not have a degree from an educational institution in the Netherlands. Check participating institutions and their current deadlines. |  |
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

### Saved page of 2026-11-29: https://www.studyinnl.org/finances/nl-scholarship

**pattern** (rules, v2-date-support):
- `degree_levels`: `["master"]`, from `You are applying for a full-time bachelor’s or master’s programme at one of the participating Dutch higher education institutions.`

**ollama** (gemma4:e4b, v2-date-support):
- `deadline_note`: `Check the institution's website for the specific deadlines for the 2027-2028 application rounds.`, from `Check the institution's website for the specific deadlines for the 2027-2028 application rounds.`
- `funding_category`: `partial`, from `Please note that this is not a full-tuition scholarship.`
- `degree_levels`: `["bachelor", "master"]`, from `The NL Scholarship is meant for international students from outside the European Economic Area (EEA) who want to do their bachelor’s or master’s in the Netherlands.`
- `countries`: `["NL"]`, from `The NL Scholarship is meant for international students from outside the European Economic Area (EEA) who want to do their bachelor’s or master’s in the Netherlands.`
- `intake_year`: `2027`, from `The application period for the 2027-2028 academic year is currently open.`
- `call_status`: `open`, from `The application period for the 2027-2028 academic year is currently open.`
