# Thai government science and technology scholarship - general public, degree study

- Key: `thai-government:science-technology-general-degree:fy2570`
- Scheme: Thai government (ก.พ.)
- In the catalogue now: draft, never checked
- Official page: https://stscholar.nstda.or.th/
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- The page is in Thai and mixes FY2569 and FY2570 content; check which year each date belongs to.
- It is a front page with news. Suggest a better page below if you find one.
- The title is Claude Code's English translation.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | Thai government science and technology scholarship - general public, degree study |  |
| `cycle` | FY2570 |  |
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

### Saved page of 2026-11-29: https://stscholar.nstda.or.th/

**pattern** (rules, v2-date-support; saw only part of the page):
- no proposal passed the checks

**ollama** (gemma4:e4b, v2-date-support; saw only part of the page):
- `application_opens`: `2026-07-07`, from `07/07/2026`
- `application_deadline`: `2026-09-18`, from `18/09/2026`
- `funding_category`: `full`, from `เพื่อศึกษาวิชา ณ ต่างประเทศ และศึกษาวิชาภายในประเทศ`
- `degree_levels`: `["master", "phd"]`, from `เพื่อศึกษาวิชา ณ ต่างประเทศ และศึกษาวิชาภายในประเทศ`
- `countries`: `["TH"]`, from `เพื่อศึกษาวิชา ณ ต่างประเทศ และศึกษาวิชาภายในประเทศ`
- `call_status`: `open`, from `ประกาศรับสมัครคัดเลือกเจ้าหน้าที่ของรัฐเพื่อรับทุนรัฐบาลทางด้านวิทยาศาสตร์และเทคโนโลยี เพื่อศึกษาวิชา ณ ต่างประเทศ และศึกษาวิชาภายในประเทศ ประจำปี 2569`
