# Scholarship record review checklist

Use this for every record before it is published. A record is only as trustworthy as this check.

## 1. Pick the source

- [ ] Use the official page of the scheme, programme or government body. Not blogs, agents or news.
- [ ] Prefer the page for the specific call or cycle (e.g. "2027 intake") over a general overview.
- [ ] Note any second official page you used (e.g. a funding FAQ) in `funding_notes`.

## 2. Fill the fields

| Field | Rule |
| --- | --- |
| `source_key` | `scheme:programme-or-country:cycle`, lowercase. New cycle = new key. Never reuse a key for a different round. |
| `scheme_slug` | Must already exist (add new schemes to `backend/seed.py` and run it first). |
| `title`, `cycle` | As the official page names them. |
| `countries` | Study destination(s), ISO codes. Not applicant nationality. Unknown → omit. |
| `degree_levels` | `bachelor`, `master`, `phd`, `master_phd`. |
| `fields_of_study` | Only tags the page clearly supports. Broad or unlisted → omit (shows as "unrecorded", not "all subjects"). |
| `funding_category` | `full` only if tuition AND living costs are covered. Tuition only → `tuition_only`. Some support → `partial`. Unclear → `unknown`. |
| `application_opens`, `application_deadline` | Only dates printed on the official page for this cycle. Put time and time zone in `deadline_note` (e.g. "12:00 UK time"). Varies by programme or not yet announced → omit and explain in `deadline_note`. |
| `call_status` | `open`/`upcoming`/`closed` only if the page says so for this cycle. Otherwise `unknown`. |
| `open_to_thai` | `true`, `false` or leave it out. See "Who can apply" below. |
| `eligibility_note` | What the page says about who can apply, short, in your own words or a brief quote. Up to 2,000 characters. |
| `english_requirement` | Test and minimum score as the page states them, e.g. "IELTS 6.5, no band below 6.0". Up to 500 characters. Not stated → leave it out. Do not fill in a usual or assumed score. |
| `official_url` | The HTTPS page you actually checked. |
| `last_checked` | The date you checked it (today). Never copy an older or guessed date. |
| `checked_by` | Who did that check: `owner` or `assistant`. Left out or `null` means the owner. An AI assistant must always write `assistant`; readers then see a notice. Changing the date of an assistant-checked record requires this field too. |

### Who can apply

- [ ] `open_to_thai: true` only if the page clearly includes Thai nationals, or all nationalities.
- [ ] `open_to_thai: false` only if the page clearly excludes Thai nationals (for example a list of eligible countries without Thailand).
- [ ] "International students" is `true` only if the page restricts no nationalities. If there is a country list or an unclear condition, check it, and leave the field out if you are still unsure.
- [ ] Anything else is unknown: leave the field out. Unknown is not the same as `false`.
- [ ] Thailand as a study destination says nothing about this field. It is about the applicant's nationality; `countries` is about where they study.
- [ ] Other limits (age, GPA, residence, work experience) do not change `open_to_thai`; put them in `eligibility_note`.
- From a review sheet: `yes` → `true`, `no` → `false`, `not stated` → leave it out.
- To remove a value recorded by mistake, set it to `null`. Leaving a field out keeps the stored value.

### Checks done by an AI assistant

- [ ] Every value has an exact quote and the URL it came from, written in the review sheet.
- [ ] `last_checked` is the date the page text was fetched, not the date of the import.
- [ ] On a record that already has values, move `last_checked` and set `checked_by: "assistant"` only if every existing value was confirmed or corrected from the page. Otherwise change nothing on that record and list it for the owner.
- [ ] Refused and manual-only sites are not read by any other tool. Their values stay unknown.

## 3. Uncertainty

- [ ] Fiscal year is not an intake year (e.g. OCSC FY2570).
- [ ] "Usually", "up to" or "may" wording goes into `funding_notes` as written, not upgraded to a promise.
- [ ] Anything not stated stays unknown. Unknown is correct data.

## 4. Import

1. Add the record with `"review_state": "draft"` to `backend/data/scholarships.json`.
2. `python import_catalogue_json.py data/scholarships.json --validate-only`
3. `python import_catalogue_json.py data/scholarships.json` (preview) — read every change.
4. Re-read the official page once more, then set `"review_state": "published"`, preview again and `--apply`.
