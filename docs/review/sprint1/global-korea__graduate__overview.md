# Global Korea Scholarship for Graduate Degrees

- Key: `global-korea:graduate:overview`
- Scheme: Global Korea Scholarship
- In the catalogue now: published, last checked 2026-11-18
- Official page: https://www.studyinkorea.go.kr/en/plan/scholarship.do
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- When screened, the page gave months without a year.

## Verify

Filled by an AI assistant (Claude), not by the owner.

| Field | Value before | Verified value |
| --- | --- | --- |
| `title` | Global Korea Scholarship for Graduate Degrees | kept (confirmed) |
| `cycle` | Programme overview - current call unverified | kept (catalogue label) |
| `countries` | KR | kept (confirmed) |
| `degree_levels` | master, phd | kept (confirmed) |
| `fields_of_study` | (empty) | unknown |
| `funding_category` | unknown | full |
| `funding_notes` | The government overview lists airfare, Korean-language training fees, tuition and monthly allowances. Award terms, eligibility and the availability of each benefit must be checked in the relevant year's guidelines. | kept (confirmed) |
| `intake_year` | (empty) | unknown |
| `application_opens` | (empty) | unknown |
| `application_deadline` | (empty) | unknown |
| `deadline_note` | (empty) | The page gives months only: applications start around February and differ by track. |
| `call_status` | unknown | unknown |
| `description` | Graduate scholarship routes at designated South Korean universities. The government overview lists nationality, age, education and academic requirements; check the current guidelines and embassy or university track for your country and subject. | kept (confirmed) |
| `open_to_thai` | (empty) | unknown |
| `eligibility_note` | (empty) | The applicant and both parents must hold non-Korean citizenship; under 40; bachelor's or master's degree; GPA at least 80%. Apply through an embassy or a university track; check the guidelines for your country. |
| `english_requirement` | (empty) | unknown |

**Checked on (YYYY-MM-DD):** 2026-11-29

**URL verified from:** https://www.studyinkorea.go.kr/en/plan/scholarship.do

**Decision (write publish or hold):** hold (catalogue state stays published)

**Skipped by the owner on 2026-11-30. Not imported.** The values in this sheet are unconfirmed proposals; they were removed from the data file and are not in the catalogue.

**My notes:**

- `title`
  - "Graduate Degrees (Master's and Doctoral Degrees)" (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
  - "GKS(Global Korea Scholarship)" (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
- `countries`
  - "pursuit of higher education in Korea." (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
- `degree_levels`
  - "master's degrees (2 years), doctoral degrees (3 years)" (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
- `funding_category`
  - "Airfare, Korean language training fees, tuition, and monthly allowances" (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
- `funding_notes`
  - "Airfare, Korean language training fees, tuition, and monthly allowances" (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
- `deadline_note`
  - "Application Period : February - March" (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
- `description`
  - "GKS-designated universities" (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
  - "Nationality: The applicant and both parents must hold non-Korean citizenship." (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
- `eligibility_note`
  - "Nationality: The applicant and both parents must hold non-Korean citizenship." (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
  - "Age: Must be under 40 years of age." (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
  - "GPA: Must have an average GPA of at least 80%" (https://www.studyinkorea.go.kr/en/plan/scholarship.do, saved snapshot 2026-11-29)
- Note: open_to_thai left unknown: the page requires non-Korean citizenship but does not say which countries take part.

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

### Saved page of 2026-11-29: https://www.studyinkorea.go.kr/en/plan/scholarship.do

**pattern** (rules, v2-date-support; saw only part of the page):
- `degree_levels`: `["phd"]`, from `Asian nationals planning to enroll in Master’s or Doctoral programs in the following academic year`

**ollama** (gemma4:e4b, v2-date-support; saw only part of the page):
- `funding_category`: `full`, from `Airfare, Korean language training fees, tuition, and monthly allowances`
- `degree_levels`: `["master", "phd"]`, from `Graduate Degrees (Master's and Doctoral Degrees)`
- `countries`: `["KR"]`, from `The Korean government provides international students with opportunities to study and offers various scholarship programs.`
- `call_status`: `open`, from `Application Period : February`
