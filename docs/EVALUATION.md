# Evaluation: how far do the extractors agree with the reviewed catalogue?

Written by `python -m evaluation.run_eval` on 2026-12-02. Reference values are frozen as of 2026-11-30 (commit `0f6fb17`); the extraction runs are from 29 November 2026. No model was called for this report. The scoring rules were fixed before any score was computed.

## Summary

For 16 scholarships, an AI assistant had already read the official pages (112 values: 7 fields each, 84 of them recorded). **Local Gemma matched 54 of the 84 recorded values; the pattern rules matched 19.** The rules were right more often when they did answer, 19/23 (83%) against Gemma's 54/79 (68%), and stayed silent more reliably where nothing is recorded (27 of 28 against 14 of 28).

**On new pages the date check mostly removed right answers.** On the pages it was designed on, it removed 4 Gemma values and none of them matched the reference. On the 11 later pages it removed 4, and 3 of them matched. Four values is very few, but they show date formats the check had not met.

**Limits in brief:** these numbers are agreement with a stronger AI, not accuracy. One assistant wrote the labels, the date check and this report. The owner's spot check found 1 wrong value in 12. The sample is small.

| Measure | Pattern rules | Gemma (gemma4:e4b) |
|---|---|---|
| Precision: proposals that match | 19/23 (83%) | 54/79 (68%) |
| Coverage: matched ÷ (matched + missed) | 19/81 (23%) | 54/73 (74%) |
| Matched out of all recorded values | 19/84 (23%) | 54/84 (64%) |
| Correct silence | 27/28 (96%) | 14/28 (50%) |
| Coverage where the reference's quote was in the input | 16/49 (33%) | 40/48 (83%) |
| Correct | 19 | 54 |
| Wrong | 3 | 11 |
| Unsupported | 1 | 14 |
| Missed | 62 | 19 |
| Correct silence (count) | 27 | 14 |

![What happened to each value, by extractor](evaluation/outcomes.svg)

## What was compared

- **Extractors:** rules with no AI (`pattern`) and local Gemma (`gemma4:e4b`). Both got the same input: the record's title and scheme name plus up to 6,000 characters of one official page ([EXTRACTION.md](EXTRACTION.md)). 8 of the 18 pages were cut to fit.
- **Pages and records:** 18 saved pages covering 17 records (EDISS has two pages). 16 records were labelled by an AI assistant and make up every table here unless it says otherwise; 1 was checked by the owner and is reported on its own.
- **Fields:** `application_opens`, `application_deadline`, `funding_category`, `degree_levels`, `countries`, `intake_year`, `call_status`. `deadline_note` is free text and is not scored. Lists must match exactly, as sets.
- **Two pages for one record:** if they give different values, that value matches nothing.

| Case | Extractor | Reference |
|---|---|---|
| Correct | proposes a value | has the same value |
| Wrong | proposes a value | has a different value |
| Unsupported | proposes a value | records nothing |
| Missed | proposes nothing | has a value |
| Correct silence | proposes nothing | records nothing |

- **Precision** = correct ÷ (correct + wrong + unsupported).
- **Coverage** = correct ÷ (correct + missed). A wrong answer does not lower it, so **matched out of all recorded values** = correct ÷ (correct + wrong + missed) is shown as well.
- **Correct silence** = correct silence ÷ (correct silence + unsupported).
- **Quote in input:** the reference often came from other pages of the same site, which the extractors never saw. The assistant's quote for a value was in the extractor's input for 52 of 84 recorded values. The same value may be stated elsewhere in the input, so this is an approximation.

## Results by field (current version, v2)

### Pattern rules

| Field | Recorded | Quote in input | Correct | Wrong | Unsupported | Missed | Silent | Precision | Coverage |
|---|---|---|---|---|---|---|---|---|---|
| `application_opens` | 9 | 7 | 1 | 0 | 0 | 8 | 7 | 1/1 (100%) | 1/9 (11%) |
| `application_deadline` | 10 | 8 | 2 | 0 | 0 | 8 | 6 | 2/2 (100%) | 2/10 (20%) |
| `funding_category` | 11 | 4 | 0 | 1 | 1 | 10 | 4 | 0/2 (0%) | 0/10 (0%) |
| `degree_levels` | 15 | 7 | 6 | 2 | 0 | 7 | 1 | 6/8 (75%) | 6/13 (46%) |
| `countries` | 15 | 7 | 4 | 0 | 0 | 11 | 1 | 4/4 (100%) | 4/15 (27%) |
| `intake_year` | 11 | 8 | 4 | 0 | 0 | 7 | 5 | 4/4 (100%) | 4/11 (36%) |
| `call_status` | 13 | 11 | 2 | 0 | 0 | 11 | 3 | 2/2 (100%) | 2/13 (15%) |

### Gemma (gemma4:e4b)

| Field | Recorded | Quote in input | Correct | Wrong | Unsupported | Missed | Silent | Precision | Coverage |
|---|---|---|---|---|---|---|---|---|---|
| `application_opens` | 9 | 7 | 6 | 0 | 2 | 3 | 5 | 6/8 (75%) | 6/9 (67%) |
| `application_deadline` | 10 | 8 | 6 | 1 | 1 | 3 | 5 | 6/8 (75%) | 6/9 (67%) |
| `funding_category` | 11 | 4 | 7 | 3 | 4 | 1 | 1 | 7/14 (50%) | 7/8 (88%) |
| `degree_levels` | 15 | 7 | 9 | 3 | 1 | 3 | 0 | 9/13 (69%) | 9/12 (75%) |
| `countries` | 15 | 7 | 8 | 0 | 1 | 7 | 0 | 8/9 (89%) | 8/15 (53%) |
| `intake_year` | 11 | 8 | 10 | 0 | 3 | 1 | 2 | 10/13 (77%) | 10/11 (91%) |
| `call_status` | 13 | 11 | 8 | 4 | 2 | 1 | 1 | 8/14 (57%) | 8/9 (89%) |

[Every proposal that did not match](evaluation/disagreements.md), with the extractor's quote.

## Did the date check help?

v2 keeps an opening date or deadline only if its quote states that day, month and year, and an intake year only if its quote contains it. **It was designed after seeing the first 7 pages**, so those are not a fair test. The other 11 pages are the fairer one (one of them is a second page of EDISS, a record also in the first set).

Only v2 was run on the later pages. v1 differs from v2 by this check alone and v2 stores what it refused, so v1 is rebuilt by restoring those values. On the first 7 pages, where both versions were really run, the rebuilt values were identical to the stored v1 values in 14 of 14 runs.

These two tables cover the assistant-labelled records. The owner-checked record, on the first 7 pages, had 3 more values removed.

| Pages | Extractor | Values removed by the check | would have matched | would not have matched |
|---|---|---|---|---|
| First 7 | Pattern rules | 0 | 0 | 0 |
| First 7 | Gemma (gemma4:e4b) | 4 | 0 | 4 |
| 11 later | Pattern rules | 0 | 0 | 0 |
| 11 later | Gemma (gemma4:e4b) | 4 | 3 | 1 |

| Pages | Extractor | Version | Date and year values proposed | of which matched | did not match | Precision, all fields | Coverage, all fields |
|---|---|---|---|---|---|---|---|
| First 7 | Pattern rules | v1 (stored) | 1 | 1 | 0 | 7/10 (70%) | 7/23 (30%) |
| First 7 | Pattern rules | v2 | 1 | 1 | 0 | 7/10 (70%) | 7/23 (30%) |
| First 7 | Gemma (gemma4:e4b) | v1 (stored) | 9 | 3 | 6 | 19/30 (63%) | 19/21 (90%) |
| First 7 | Gemma (gemma4:e4b) | v2 | 5 | 3 | 2 | 19/26 (73%) | 19/23 (83%) |
| 11 later | Pattern rules | v1 (rebuilt) | 6 | 6 | 0 | 12/13 (92%) | 12/65 (18%) |
| 11 later | Pattern rules | v2 | 6 | 6 | 0 | 12/13 (92%) | 12/65 (18%) |
| 11 later | Gemma (gemma4:e4b) | v1 (rebuilt) | 29 | 23 | 6 | 42/61 (69%) | 42/57 (74%) |
| 11 later | Gemma (gemma4:e4b) | v2 | 25 | 20 | 5 | 39/57 (68%) | 39/57 (68%) |

### What it removed on the later pages

| Record | Field | Value removed | Extractor's quote | Against the reference |
|---|---|---|---|---|
| thai-government:science-technology-general-degree:fy2570 | `intake_year` | 2026 | ประจำปี 2569 | nothing recorded |
| erasmus-mundus:cybersure:2027 | `application_opens` | 2026-11-16 | Applications open November 16th. 2026 from 09:00 AM (GMT +1) | matched |
| erasmus-mundus:cybersure:2027 | `application_deadline` | 2027-01-04 | and will be closed by January 4th. 2027 23:59 PM (GMT +1). | matched |
| erasmus-mundus:ediss:2027-2029 | `application_deadline` | 2027-01-12 | and closing on 12.01.2027 at 3:00 pm Helsinki time. | matched |

- **CYBERSURE:** the page writes "November 16th. 2026" and "January 4th. 2027". The check does not accept a full stop after "th" (with a comma it does). Both dates were right.
- **EDISS:** "12.01.2027" could mean 12 January or 1 December, so the check refuses it on purpose. The value was right.
- **Thai government science scholarship:** "2569" is the Thai (Buddhist era) year of the budget round, offered as an intake year. The reference records none; a budget year is not necessarily an intake year.

The check was left as it is. Changing it now would tune it on the very pages that test it.

### Next: v3, to be tested on pages not yet seen

A later check, `v3-date-formats`, reads "16th." forms and Thai dates and years. It was frozen in commit `4850403`, after this report's results and before any page of data batch 2 was opened ([EXTRACTION.md](EXTRACTION.md)). Because it was written from the failures above, **it is not scored on these 18 pages**. It will be measured on batch 2's new pages, as an unseen test, against v2 on the same answers.

Everything each guardrail refused (all fields):

| Pages | Extractor | Version | Runs | Quote not on page | Invalid value | Date or year not in quote | Unknown field |
|---|---|---|---|---|---|---|---|
| First 7 | Pattern rules | v1 | 7 | 0 | 0 | 0 | 0 |
| First 7 | Pattern rules | v2 | 7 | 0 | 0 | 0 | 0 |
| First 7 | Gemma (gemma4:e4b) | v1 | 7 | 2 | 3 | 0 | 0 |
| First 7 | Gemma (gemma4:e4b) | v2 | 7 | 2 | 3 | 7 | 0 |
| 11 later | Pattern rules | v2 | 11 | 0 | 0 | 0 | 0 |
| 11 later | Gemma (gemma4:e4b) | v2 | 11 | 11 | 0 | 4 | 0 |

## Typical mistakes

Read from the [list of mismatches](evaluation/disagreements.md); these are observations, not measurements.

- **"Will open" read as "open".** Gemma gave `call_status: open` for IFRoS, Manaaki and CYBERUS, recorded as upcoming. For CYBERUS the site's own pages disagreed at the time, and the page Gemma saw does invite applications.
- **Full funding from a slogan or a heading,** such as "Get Fully Funded to Change the World!" A verified quote shows the words are on the page, not that they support the value.
- **Old content on a current page.** The Thai science page mixes two years' rounds, and Gemma took dates from the earlier round.
- **The rules miss most things** because they answer only when one line states the value without ambiguity.

## Unsupported values and silence

| Extractor | Values the reference does not record | Proposed anyway (unsupported) | Stayed silent |
|---|---|---|---|
| Pattern rules | 28 | 1 | 27/28 (96%) |
| Gemma (gemma4:e4b) | 28 | 14 | 14/28 (50%) |

"Unsupported" means the reference records nothing. Some of those may be real statements on the page that the labeller left out or chose not to record.

## The owner-checked record

1 record with a saved page was checked by the owner, not the assistant: `global-korea:graduate:overview`. Counts only; one record supports no percentage.

| Extractor | Correct | Wrong | Unsupported | Missed | Correct silence |
|---|---|---|---|---|---|
| Pattern rules | 0 | 1 | 0 | 1 | 5 |
| Gemma (gemma4:e4b) | 2 | 0 | 2 | 0 | 3 |

## Time and tokens

| Extractor | Version | Pages | Average time per page | Tokens in | Tokens out |
|---|---|---|---|---|---|
| Pattern rules | v1 | 7 | under 0.1 s | — | — |
| Pattern rules | v2 | 18 | under 0.1 s | — | — |
| Gemma (gemma4:e4b) | v1 | 7 | 6.7 s | 11,152 | 2,471 |
| Gemma (gemma4:e4b) | v2 | 18 | 6.4 s | 23,740 | 6,280 |

## What the catalogue shows

The 23 published records as they stood on 2026-12-02. This section describes a small, hand-picked catalogue, not scholarships in general.

**Funding**

| Funding | Records |
|---|---|
| Full | 8 |
| Partial | 4 |
| Tuition only | 1 |
| Not recorded | 10 |

**Open to Thai nationals**

| Answer | Records |
|---|---|
| Yes | 12 |
| No | 0 |
| Not recorded | 11 |

**Degree levels** (a record can have several)

| Level | Records |
|---|---|
| Bachelor's | 1 |
| Master's | 21 |
| PhD | 11 |
| Combined master's / PhD | 2 |

**Study destinations** (a joint programme counts in each of its countries)

| Destination | Records |
|---|---|
| Spain | 4 |
| France | 4 |
| United Kingdom | 3 |
| Italy | 3 |
| Estonia | 2 |
| Finland | 2 |
| Hungary | 2 |
| Japan | 2 |
| Netherlands | 2 |
| Sweden | 2 |
| Austria | 1 |
| Australia | 1 |
| Belgium | 1 |
| Germany | 1 |
| Denmark | 1 |
| Hong Kong | 1 |
| Croatia | 1 |
| South Korea | 1 |
| Luxembourg | 1 |
| Norway | 1 |
| New Zealand | 1 |
| Poland | 1 |
| Saudi Arabia | 1 |
| Singapore | 1 |
| Slovenia | 1 |
| Thailand | 1 |
| United States | 1 |
| Not recorded | 2 |

**Deadlines by month**

![Application deadlines by month](evaluation/deadlines.svg)

| Month | Records |
|---|---|
| Dec 2026 | 2 |
| Jan 2027 | 3 |
| Feb 2027 | 2 |
| Mar 2027 | 3 |
| Apr 2027 | 1 |
| No deadline recorded | 12 |

## How much to trust this

- **The reference is mostly an AI's reading, not a person's.** The main numbers measure agreement with a stronger AI, not accuracy.
- **One assistant (Claude) wrote the labels, designed the date check and wrote this evaluation.** None of the three is independent of the others.
- **The owner's spot check is tiny.** 12 of 15 sampled values were answered, on 4 records; 1 was wrong (DAAD, open to Thai nationals). That field is not scored here. On scored fields it covers only deadlines and funding: 0 wrong of 8. It says nothing about opening dates, degrees, countries, intake year or call status.
- **The first 7 pages are not unseen** by the date check. The rules and the prompt were written from test fixtures and not tuned on real pages.
- **Small samples.** 16 records × 7 fields, and the fields of one record are not independent. No significance is claimed.
- **Easier pages.** Pages that refused the fetcher or could not be read are absent (OCSC, UPF, Oxford, NUS, GIST, Australian RTP, DEAI, TaiwanICDF, KAUST).
- **Some hints were seen.** The assistant did not open extractor output while labelling, but had seen the HKPFS hints earlier that day ([review sheets](review/sprint1/README.md)). Dates read while screening candidates had also been shown in chat.
- **One model, one run each,** at temperature 0, on one computer.
- **The labeller had more to read** than the extractors: several pages per record, including headers, footers and country lists that the page text drops.

## What I'd do next

1. A human-verified answer key for 20 records, filled without seeing the assistant's values, so that accuracy can be reported for both the extractors and the assistant.
2. Give the extractors the same set of pages the labeller read, to separate "could not read it" from "never saw it".
3. Measure the v3 date check (described above) on data batch 2's pages.
4. Run Gemini on the same inputs (it has never been called).

## Reproduce

From `backend`, with the database up:

```
python -m evaluation.freeze_reference    # reference.json, from Git history
python -m evaluation.run_eval            # this report and its charts
python -m unittest discover -s tests -p test_evaluation.py
```

The saved pages and extraction runs exist only in the owner's local database, so another computer can read the report but cannot recompute it.
