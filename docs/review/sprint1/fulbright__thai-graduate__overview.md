# Fulbright Thai Graduate Scholarship (TGS)

- Key: `fulbright:thai-graduate:overview`
- Scheme: Fulbright
- In the catalogue now: published, last checked 2026-11-17
- Official page: https://www.fulbrightthai.org/tgs
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- When screened, the page gave months without a year.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | Fulbright Thai Graduate Scholarship (TGS) |  |
| `cycle` | Programme overview - dated call unverified |  |
| `countries` | US |  |
| `degree_levels` | master, phd |  |
| `fields_of_study` | (empty) |  |
| `funding_category` | partial |  |
| `funding_notes` | Usually partial support. Annual caps: USD 46,000 for master's or USD 40,000 for PhD, each for up to two years. Other benefits include flights, insurance and visa sponsorship. Uncovered costs may remain. Dated intake and opening are unverified; broad field coverage is not indexed. |  |
| `intake_year` | (empty) |  |
| `application_opens` | (empty) |  |
| `application_deadline` | (empty) |  |
| `deadline_note` | (empty) |  |
| `call_status` | unknown |  |
| `description` | US graduate study for eligible Thai applicants, excluding clinical practice. Master's and PhD routes are separate. Check eligibility on the official page. |  |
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

### Saved page of 2026-11-29: https://www.fulbrightthai.org/tgs

**pattern** (rules, v2-date-support; saw only part of the page):
- `funding_category`: `full`, from `1. Is the Fulbright grant fully funded?`
- `degree_levels`: `["master", "phd"]`, from `Master’s study: TOEFL iBT 80, IELTS 6.5 (Academic) or Duolingo 120+ Doctoral study: TOEFL iBT 100, IELTS 7.5 (Academic) or Duolingo 140+`

**ollama** (gemma4:e4b, v2-date-support; saw only part of the page):
- `deadline_note`: `Up to 2 years`, from `Up to 2 years`
- `funding_category`: `partial`, from `In most cases, the TGS program provides partial financial support.`
- `degree_levels`: `["master", "phd"]`, from `Master’s or doctoral study in the U.S.`
- `countries`: `["US"]`, from `The Thailand Graduate Scholarship (TGS) Program empowers outstanding Thai individuals to pursue graduate degrees in the United States through the world-renowned Fulbright Program.`
- `intake_year`: `2018`, from `2018 TGS in Ocean Climate at Texas A&M University`
- `call_status`: `closed`, from `2018 TGS in Ocean Climate at Texas A&M University`
