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

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | VISTEC graduate student admission |  |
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

### Saved page of 2026-11-29: https://www.vistec.ac.th/

**pattern** (rules, v2-date-support; saw only part of the page):
- `funding_category`: `full`, from `Get Fully Funded to Change the World!&nbsp;VISTEC Student Admission 2027 is Officially OPEN 🚀✨📍Apply here:&nbsp;https://admission.vistec.ac.th/⏰ Applications Open:&nbsp;October 1, 2026 &ndash; February 15,2027&nbsp;Please come and explore more about us:📍 VISTEC Admission Roadshow 20271) December 9, 2026 | PTT Headquarters, Bangkok.2) January 17, 2027 | SCBx Stage, 4th Floor at Siam Paragon, &nbsp; Bangkok.📍&nbsp;VISTEC Open House 2027January 30, 2027 | VISTEC, Wangchan Valley, Rayong.*Please note that we provide the shuttle buses between PTT Headquarters (Bangkok) and VISTEC on this day.Register here: https://forms.cloud.microsoft/----------------------------------------For More InformationIf you have any questions or need additional information, please feel free to contact us.📧`

**ollama** (gemma4:e4b, v2-date-support; saw only part of the page):
- `funding_category`: `full`, from `Get Fully Funded to Change the World!`
- `degree_levels`: `["master"]`, from `VISTEC Student Admission 2027 is Officially OPEN 🚀✨`
- `countries`: `["TH"]`, from `VISTEC Student Admission 2027 is Officially OPEN 🚀✨`
- `intake_year`: `2027`, from `VISTEC Student Admission 2027 is Officially OPEN 🚀✨`
- `call_status`: `open`, from `VISTEC Student Admission 2027 is Officially OPEN 🚀✨`
