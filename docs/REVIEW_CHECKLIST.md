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
| `official_url` | The HTTPS page you actually checked. |
| `last_checked` | The date you checked it (today). Never copy an older or guessed date. |

## 3. Uncertainty

- [ ] Fiscal year is not an intake year (e.g. OCSC FY2570).
- [ ] "Usually", "up to" or "may" wording goes into `funding_notes` as written, not upgraded to a promise.
- [ ] Anything not stated stays unknown. Unknown is correct data.

## 4. Import

1. Add the record with `"review_state": "draft"` to `backend/data/scholarships.json`.
2. `python import_catalogue_json.py data/scholarships.json --validate-only`
3. `python import_catalogue_json.py data/scholarships.json` (preview) — read every change.
4. Re-read the official page once more, then set `"review_state": "published"`, preview again and `--apply`.
