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

Filled by an AI assistant (Claude), not by the owner.

| Field | Value before | Verified value |
| --- | --- | --- |
| `title` | Thai government science and technology scholarship - general public, degree study | kept (identity, not re-quoted) |
| `cycle` | FY2570 | kept (identity, not re-quoted) |
| `countries` | (empty) | unknown |
| `degree_levels` | (empty) | master, master_phd, phd |
| `fields_of_study` | (empty) | unknown |
| `funding_category` | (empty) | unknown |
| `funding_notes` | (empty) | unknown |
| `intake_year` | (empty) | unknown |
| `application_opens` | (empty) | unknown |
| `application_deadline` | (empty) | 2026-12-29 |
| `deadline_note` | (empty) | Applications close 29 December 2569 (2026), applied for through the OCSC site named on the page. FY2570 is a budget year, not an intake year. |
| `call_status` | (empty) | open |
| `description` | (empty) | Thai government science and technology scholarship for degree study, awarded by competitive examination. The announcement lists 81 awards. |
| `open_to_thai` | (empty) | unknown |
| `eligibility_note` | (empty) | unknown |
| `english_requirement` | (empty) | unknown |

**Checked on (YYYY-MM-DD):** 2026-11-29

**URL verified from:** https://stscholar.nstda.or.th/

**Decision (write publish or hold):** publish

**Imported on 2026-11-29.**

**My notes:**

- `degree_levels`
  - "เป็นทุนที่สอบแข่งขันบุคคลเพื่อไปศึกษาในระดับปริญญาโท ,ปริญญาโท-เอก และปริญญาเอก" (https://stscholar.nstda.or.th/, saved snapshot 2026-11-29)
- `application_deadline`
  - "เปิดรับสมัครแล้ววันนี้ ถึง 29 ธันวาคม 2569" (https://stscholar.nstda.or.th/, saved snapshot 2026-11-29)
  - "ทุนบุคคลทั่วไประดับปริญญา ประจำปี 2570" (https://stscholar.nstda.or.th/, saved snapshot 2026-11-29)
- `deadline_note`
  - "เปิดรับสมัครแล้ววันนี้ ถึง 29 ธันวาคม 2569" (https://stscholar.nstda.or.th/, saved snapshot 2026-11-29)
  - "https://scholar.ocsc.go.th" (https://stscholar.nstda.or.th/, saved snapshot 2026-11-29)
- `call_status`
  - "เปิดรับสมัครแล้ววันนี้ ถึง 29 ธันวาคม 2569" (https://stscholar.nstda.or.th/, saved snapshot 2026-11-29)
- `description`
  - "เป็นทุนที่สอบแข่งขันบุคคลเพื่อไปศึกษาในระดับปริญญาโท" (https://stscholar.nstda.or.th/, saved snapshot 2026-11-29)
  - "จำนวน 81 ทุน" (https://stscholar.nstda.or.th/, saved snapshot 2026-11-29)
- `countries` left unknown: The page says abroad without naming countries.
- `funding_category` left unknown: Not stated on the page.
- `open_to_thai` left unknown: The page does not state a nationality rule; the announcement is a PDF, which the fetcher does not read.
- `application_opens` left unknown: No full opening date.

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
- open_to_thai, eligibility_note and english_requirement are catalogue fields since U1.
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
