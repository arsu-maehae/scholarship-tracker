# IPCVai - Erasmus Mundus Joint Master in Artificial Intelligence for Image Processing and Computer Vision

- Key: `erasmus-mundus:ipcvai:2027-2029`
- Scheme: Erasmus Mundus
- In the catalogue now: draft, never checked
- Official page: https://ipcv.eu/
- Saved copy: 2026-11-29

> This sheet is committed to GitHub. Keep personal details out of **My notes**.

**Watch for:**

- The saved page is the programme's front page; its application pages may say more.

## Verify

Open the official page yourself and write only what you read there.

| Field | Current catalogue value | Verified value |
| --- | --- | --- |
| `title` | IPCVai - Erasmus Mundus Joint Master in Artificial Intelligence for Image Processing and Computer Vision |  |
| `cycle` | 2027-2029 |  |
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

### Saved page of 2026-11-29: https://ipcv.eu/

**pattern** (rules, v2-date-support; saw only part of the page):
- `degree_levels`: `["master"]`, from `The overall objective of the IPCVAI program is to provide and enhance an attractive joint international program that, via our innovative training actions and capacity-building initiatives, is a reference in the Image Processing and Computer Vision domain. Fully taught in English, this 120 ECTS master program is an invaluable and highly demanded source for top-qualified professionals, which helps cover an increasing talent gap in today’s high-tech companies. The program leads to Three Master’s Degrees in Image Processing and Computer Vision and has the ambition to provide Joint Degrees. It is set up with the contribution of an extended network of associated partners, who provide our graduates with knowledge, expertise, and internships.`

**ollama** (gemma4:e4b, v2-date-support; saw only part of the page):
- `application_opens`: `2026-11-01`, from `November 1, 2026 - February 2, 2027`
- `application_deadline`: `2027-02-02`, from `November 1, 2026 - February 2, 2027`
- `deadline_note`: `February 2, 2027`, from `November 1, 2026 - February 2, 2027`
- `funding_category`: `full`, from `IPCVAI offers Erasmus Mundus scholarships and a limited number of half-fee waivers for self-funded students, ensuring opportunities for talented students from all economic backgrounds.`
- `degree_levels`: `["master"]`, from `Fully taught in English, this 120 ECTS master program is an invaluable and highly demanded source for top-qualified professionals`
- `countries`: `["ES", "FR", "HU"]`, from `Semester 1: Pázmány Péter Catholic University, Budapest, Hungary (PPKE) Semester 2: Universidad Autónoma de Madrid, Spain (UAM) Semester 3: University of Bordeaux, France (UBx)`
- `intake_year`: `2027`, from `NEW CALL FOR APPLICATIONS 2027 - 2029`
- `call_status`: `open`, from `NEW CALL FOR APPLICATIONS 2027 - 2029`
