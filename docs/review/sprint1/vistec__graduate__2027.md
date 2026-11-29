# VISTEC graduate student admission

- Key: `vistec:graduate:2027`
- Scheme: VISTEC
- In the catalogue now: draft, never checked
- Official page: https://www.vistec.ac.th/
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- The saved page is the institute's front page; the admission notice is a news item.
- The automated fetcher could not connect to admission.vistec.ac.th. Check it in your browser.

## Verify

Filled by an AI assistant (Claude), not by the owner.

| Field | Value before | Verified value |
| --- | --- | --- |
| `title` | VISTEC graduate student admission | kept (identity, not re-quoted) |
| `cycle` | 2027 intake | kept (identity, not re-quoted) |
| `countries` | (empty) | TH |
| `degree_levels` | (empty) | unknown |
| `fields_of_study` | (empty) | unknown |
| `funding_category` | (empty) | unknown |
| `funding_notes` | (empty) | The 2027 announcement says "Get Fully Funded" without saying what is covered. |
| `intake_year` | (empty) | 2027 |
| `application_opens` | (empty) | 2026-10-01 |
| `application_deadline` | (empty) | 2027-02-15 |
| `deadline_note` | (empty) | unknown |
| `call_status` | (empty) | open |
| `description` | (empty) | Graduate student admission at VISTEC, a research institute in Rayong, Thailand. |
| `open_to_thai` | (empty) | unknown |
| `eligibility_note` | (empty) | unknown |
| `english_requirement` | (empty) | unknown |

**Checked on (YYYY-MM-DD):** 2026-11-29

**URL verified from:** https://www.vistec.ac.th/

**Decision (write publish or hold):** publish

**Imported on 2026-11-29.**

**My notes:**

- `countries`
  - "is located in Wangchan Valley, Rayong, Thailand." (https://www.vistec.ac.th/, saved snapshot 2026-11-29)
- `funding_notes`
  - "Get Fully Funded to Change the World!" (https://www.vistec.ac.th/, saved snapshot 2026-11-29)
- `intake_year`
  - "VISTEC Student Admission 2027 is Officially OPEN" (https://www.vistec.ac.th/, saved snapshot 2026-11-29)
- `application_opens`
  - "Applications Open:&nbsp;October 1, 2026 &ndash; February 15,2027" (https://www.vistec.ac.th/, saved snapshot 2026-11-29)
- `application_deadline`
  - "October 1, 2026 &ndash; February 15,2027" (https://www.vistec.ac.th/, saved snapshot 2026-11-29)
- `call_status`
  - "VISTEC Student Admission 2027 is Officially OPEN" (https://www.vistec.ac.th/, saved snapshot 2026-11-29)
- `description`
  - "World-Class Graduate and Research Institute for Science and Technology" (https://www.vistec.ac.th/, saved snapshot 2026-11-29)
- `degree_levels` left unknown: The page says "graduate" without naming master's or PhD.
- `funding_category` left unknown: "Fully funded" does not say tuition and living costs.
- `open_to_thai` left unknown: Not stated.
- `english_requirement` left unknown: Not stated; the admission site could not be read.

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

### Saved page of 2026-11-29: https://www.vistec.ac.th/

**pattern** (rules, v2-date-support; saw only part of the page):
- `funding_category`: `full`, from `Get Fully Funded to Change the World!&nbsp;VISTEC Student Admission 2027 is Officially OPEN 🚀✨📍Apply here:&nbsp;https://admission.vistec.ac.th/⏰ Applications Open:&nbsp;October 1, 2026 &ndash; February 15,2027&nbsp;Please come and explore more about us:📍 VISTEC Admission Roadshow 20271) December 9, 2026 | PTT Headquarters, Bangkok.2) January 17, 2027 | SCBx Stage, 4th Floor at Siam Paragon, &nbsp; Bangkok.📍&nbsp;VISTEC Open House 2027January 30, 2027 | VISTEC, Wangchan Valley, Rayong.*Please note that we provide the shuttle buses between PTT Headquarters (Bangkok) and VISTEC on this day.Register here: https://forms.cloud.microsoft/----------------------------------------For More InformationIf you have any questions or need additional information, please feel free to contact us.📧`

**ollama** (gemma4:e4b, v2-date-support; saw only part of the page):
- `funding_category`: `full`, from `Get Fully Funded to Change the World!`
- `degree_levels`: `["master"]`, from `VISTEC Student Admission 2027 is Officially OPEN 🚀✨`
- `countries`: `["TH"]`, from `VISTEC Student Admission 2027 is Officially OPEN 🚀✨`
- `intake_year`: `2027`, from `VISTEC Student Admission 2027 is Officially OPEN 🚀✨`
- `call_status`: `open`, from `VISTEC Student Admission 2027 is Officially OPEN 🚀✨`
