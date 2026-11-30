# Data sprint 1: owner spot check

The values below were read from official pages by an AI assistant. The owner checks them on the page and answers **yes** (the page supports the value) or **no**.
For a value recorded as missing or unknown, **yes** means the page really does not state it.

Sample: 5 of the 18 assistant-checked records, drawn with Python `random.Random(3375).sample` over the keys in alphabetical order. One draw, no redraw.

## Fulbright Thai Graduate Scholarship (TGS)

Key: `fulbright:thai-graduate:overview`

| No. | Value | Recorded | Check at | Owner answer |
| --- | --- | --- | --- | --- |
| 1 | Deadline | no deadline recorded | https://www.fulbrightthai.org/tgs | yes |
| 2 | Funding | partial | https://www.fulbrightthai.org/tgs | yes |
| 3 | Open to Thai nationals | yes | https://www.fulbrightthai.org/tgs | yes |

## Global Korea Scholarship for Graduate Degrees

Key: `global-korea:graduate:overview`

| No. | Value | Recorded | Check at | Owner answer |
| --- | --- | --- | --- | --- |
| 4 | Deadline | no deadline recorded | https://www.studyinkorea.go.kr/en/plan/scholarship.do | not answered |
| 5 | Funding | full | https://www.studyinkorea.go.kr/en/plan/scholarship.do | not answered |
| 6 | Open to Thai nationals | unknown (not stated on the pages read) | https://www.studyinkorea.go.kr/en/plan/scholarship.do | not answered |

## NL Scholarship

Key: `nl-scholarship:bachelor-master:overview`

| No. | Value | Recorded | Check at | Owner answer |
| --- | --- | --- | --- | --- |
| 7 | Deadline | no deadline recorded | https://www.studyinnl.org/finances/nl-scholarship | yes |
| 8 | Funding | partial | https://www.studyinnl.org/finances/nl-scholarship | yes |
| 9 | Open to Thai nationals | yes | https://www.studyinnl.org/finances/nl-scholarship | yes |

## VISTEC graduate student admission

Key: `vistec:graduate:2027`

| No. | Value | Recorded | Check at | Owner answer |
| --- | --- | --- | --- | --- |
| 10 | Deadline | 2027-02-15 | https://www.vistec.ac.th/ | yes |
| 11 | Funding | unknown | https://www.vistec.ac.th/ | yes |
| 12 | Open to Thai nationals | unknown (not stated on the pages read) | https://www.vistec.ac.th/ | yes |

## DAAD Study Scholarships for STEM Disciplines

Key: `daad:stem-masters:2027-2028`

| No. | Value | Recorded | Check at | Owner answer |
| --- | --- | --- | --- | --- |
| 13 | Deadline | no deadline recorded | https://www2.daad.de/deutschland/stipendium/datenbank/en/21148-scholarship-database?detail=57742130 | yes |
| 14 | Funding | partial | https://www2.daad.de/deutschland/stipendium/datenbank/en/21148-scholarship-database?detail=57742130 | yes |
| 15 | Open to Thai nationals | unknown (not stated on the pages read) | https://www2.daad.de/deutschland/stipendium/datenbank/en/21148-scholarship-database?detail=57742130 | **no** |

## Result

Answered by the owner on 29 November 2026.

- 12 values answered: 11 supported, 1 not.
- 3 values not answered (4 to 6, Global Korea): the reply still held the blank template for that line. They are **not** checked. On 30 November the owner chose to skip Global Korea: it stays unchanged in the catalogue, and its unconfirmed values were removed from the data file.

### No. 15, DAAD, Open to Thai nationals

Owner: "the page's country list includes Thailand and says only listed countries can apply, so open_to_thai should be true."

Confirmed on the page and corrected to **yes** before the import. Two causes of the miss:

1. The assistant read only the first 95 of 156 lines of the saved page, and the rule is near the end.
2. The country list is a drop-down, which the pipeline's text extraction removes, so "Thailand" was not in the saved text.

The page says the listed "country" is where the applicant lives and applies from, not nationality. The eligibility note says so.

### Re-check of Thai eligibility on the other records

The raw HTML of the other pages used for the 18 records was searched for "Thailand" and country drop-downs, and the pages of the six records still unknown were searched for nationality wording. No other value changed. Not covered: one KAUST page that could not be re-fetched (its saved text was searched), PDF announcements, and lists loaded by scripts.
