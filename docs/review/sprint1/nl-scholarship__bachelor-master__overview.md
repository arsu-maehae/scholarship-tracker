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

Filled by an AI assistant (Claude), not by the owner.

| Field | Value before | Verified value |
| --- | --- | --- |
| `title` | NL Scholarship | kept (confirmed) |
| `cycle` | Programme overview - institution calls vary | kept (catalogue label) |
| `countries` | NL | kept (confirmed) |
| `degree_levels` | bachelor, master | kept (confirmed) |
| `fields_of_study` | (empty) | unknown |
| `funding_category` | partial | kept (confirmed) |
| `funding_notes` | The official overview states a EUR 5,000 award in the first year and says it is not a full-tuition scholarship. Check the institution's specific terms and remaining costs. | kept (confirmed) |
| `intake_year` | (empty) | unknown |
| `application_opens` | (empty) | unknown |
| `application_deadline` | (empty) | unknown |
| `deadline_note` | (empty) | Each institution sets its own deadline. |
| `call_status` | unknown | unknown |
| `description` | For applicants with non-EEA nationality applying to a full-time bachelor's or master's programme at a participating Dutch institution. Applicants must meet that institution's requirements and must not have a degree from an educational institution in the Netherlands. Check participating institutions and their current deadlines. | kept (confirmed) |
| `open_to_thai` | (empty) | true |
| `eligibility_note` | (empty) | Non-EEA nationals applying to a full-time bachelor's or master's programme at a participating institution, who have no degree from a Dutch institution. |
| `english_requirement` | (empty) | unknown |

**Checked on (YYYY-MM-DD):** 2026-11-29

**URL verified from:** https://www.studyinnl.org/finances/nl-scholarship

**Decision (write publish or hold):** publish

**Imported on 2026-11-29.**

**My notes:**

- `title`
  - "NL Scholarship" (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
- `countries`
  - "who want to do their bachelor’s or master’s in the Netherlands." (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
- `degree_levels`
  - "full-time bachelor’s or master’s programme" (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
- `funding_category`
  - "The scholarship amounts to € 5,000." (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
  - "this is not a full-tuition scholarship." (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
- `funding_notes`
  - "You will receive this in the first year of your studies." (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
- `deadline_note`
  - "Check the institution's website for the specific deadlines" (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
- `description`
  - "Your nationality is non-EEA." (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
  - "You do not have a degree from an education institution in the Netherlands." (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
- `open_to_thai`
  - "international students from outside the European Economic Area (EEA)" (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
  - "Your nationality is non-EEA." (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
- `eligibility_note`
  - "Your nationality is non-EEA." (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
  - "participating Dutch higher education institutions." (https://www.studyinnl.org/finances/nl-scholarship, saved snapshot 2026-11-29)
- Note: The page also says the 2027-2028 application period is currently open. Not recorded, because this record is a programme overview, not one cycle.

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
- open_to_thai, eligibility_note and english_requirement are catalogue fields since U1.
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
