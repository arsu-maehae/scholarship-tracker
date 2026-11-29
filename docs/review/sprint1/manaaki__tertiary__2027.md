# Manaaki New Zealand Scholarships - international tertiary students

- Key: `manaaki:tertiary:2027`
- Scheme: Manaaki New Zealand Scholarships
- In the catalogue now: draft, never checked
- Official page: https://www.nzscholarships.govt.nz/international-tertiary-students/
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- Eligibility is by country: check whether Thailand is listed.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | Manaaki New Zealand Scholarships - international tertiary students |  |
| `cycle` | 2027 intake |  |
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

### Saved page of 2026-11-29: https://www.nzscholarships.govt.nz/international-tertiary-students/

**pattern** (rules, v2-date-support):
- `countries`: `["NZ"]`, from `Why study in New Zealand`

**ollama** (gemma4:e4b, v2-date-support):
- `application_opens`: `2027-03-01`, from `The application portal for the 2027 Manaaki New Zealand Scholarships tertiary intake will open on 1 March 2027`
- `application_deadline`: `2027-03-31`, from `The application portal for the 2027 Manaaki New Zealand Scholarships tertiary intake will open on 1 March 2027 and close on 31 March 2027`
- `funding_category`: `full`, from `Scholarships for international tertiary students`
- `degree_levels`: `["bachelor", "master", "phd"]`, from `Scholarships for undergraduate and postgraduate study`
- `intake_year`: `2027`, from `The application portal for the 2027 Manaaki New Zealand Scholarships tertiary intake will open on 1 March 2027 and close on 31 March 2027.`
- `call_status`: `open`, from `The application portal for the 2027 Manaaki New Zealand Scholarships tertiary intake will open on 1 March 2027 and close on 31 March 2027.`
