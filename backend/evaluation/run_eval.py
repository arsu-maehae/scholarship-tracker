"""Write docs/EVALUATION.md and its charts from the stored extraction runs.

  python -m evaluation.run_eval      (from backend, database up)

Reads the database in a read-only transaction and calls no model. The reference
values are frozen in reference.json; runs started after CUTOFF are ignored. Only
the catalogue section follows today's records.
"""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path

from evaluation.charts import BLUE, GREY, ORANGE, bar_chart
from evaluation.score import (CONFLICT, DATES, LISTS, OUTCOMES, SCORED, current_values, merge, normalise_value,
                              outcome, rates, rebuild_v1, share)
from extraction.checks import normalise
from extraction.inputs import build_input

CUTOFF = datetime(2026, 12, 1, tzinfo=timezone.utc)
V1, V2 = "v1-title-scheme", "v2-date-support"
EXTRACTORS = (("pattern", "Pattern rules"), ("ollama", "Gemma (gemma4:e4b)"))
CHECKS = (("quote", "Quote not on page"), ("value", "Invalid value"),
          ("support", "Date or year not in quote"), ("field", "Unknown field"))
DATE_CHECKED = (*DATES, "intake_year")
COUNTRY_NAMES = {
    "AT": "Austria", "AU": "Australia", "BE": "Belgium", "DE": "Germany", "DK": "Denmark", "EE": "Estonia",
    "ES": "Spain", "FI": "Finland", "FR": "France", "GB": "United Kingdom", "HK": "Hong Kong", "HR": "Croatia",
    "HU": "Hungary", "IT": "Italy", "JP": "Japan", "KR": "South Korea", "LU": "Luxembourg", "NL": "Netherlands",
    "NO": "Norway", "NZ": "New Zealand", "PL": "Poland", "SA": "Saudi Arabia", "SE": "Sweden", "SG": "Singapore",
    "SI": "Slovenia", "TH": "Thailand", "US": "United States"}
DOCS = Path(__file__).resolve().parents[2] / "docs"
REFERENCE = Path(__file__).with_name("reference.json")


# --- reading ----------------------------------------------------------------

def load(engine):
    """(runs, published records). Nothing is written: the transaction is read-only."""
    from sqlalchemy import text

    with engine.connect().execution_options(postgresql_readonly=True) as connection:
        runs = [dict(row) for row in connection.execute(text("""
            SELECT r.id, r.extractor, r.model, r.prompt_version AS version, r.proposed, r.rejected,
                   r.duration_ms, r.tokens_in, r.tokens_out, r.input_hash, r.input_truncated, r.started_at,
                   cs.id AS source_id, s.source_key, s.title, sch.name AS scheme, sn.text AS page
            FROM extraction_runs r
            JOIN source_snapshots sn ON sn.id = r.snapshot_id
            JOIN catalogue_sources cs ON cs.id = sn.source_id
            JOIN scholarships s ON s.id = cs.scholarship_id
            JOIN scholarship_schemes sch ON sch.id = s.scheme_id
            WHERE r.status = 'ok' AND r.started_at < :cutoff
            ORDER BY r.started_at, r.id"""), {"cutoff": CUTOFF}).mappings()]
        published = [dict(row) for row in connection.execute(text("""
            SELECT source_key, funding_category, open_to_thai, degree_levels, countries, application_deadline
            FROM scholarships WHERE review_state = 'published' ORDER BY source_key""")).mappings()]
    return runs, published


# --- computing --------------------------------------------------------------

class Data:
    def __init__(self, runs, reference):
        self.records = reference["records"]
        self.latest = {(run["source_id"], run["extractor"], run["version"]): run for run in runs}
        self.source_record = {run["source_id"]: run["source_key"] for run in runs}
        current = {source for source, _, version in self.latest if version == V2}
        self.first = {source for source, _, version in self.latest if version == V1}
        self.later = current - self.first
        self.pages = current | self.first
        self.inputs = {}
        for run in self.latest.values():
            built = build_input(run["title"], run["scheme"], run["page"])
            # Rebuilt from the stored page: it must be exactly what the run was given.
            if built.digest != run["input_hash"]:
                raise ValueError(f"Run {run['id']}: the rebuilt input differs from the stored one")
            self.inputs[run["source_id"]] = built

    def values(self, source, extractor, how):
        if how == "v1":
            return current_values(self.latest[source, extractor, V1]["proposed"])
        run = self.latest[source, extractor, V2]
        return rebuild_v1(run["proposed"], run["rejected"]) if how == "v1-rebuilt" else current_values(run["proposed"])

    def records_for(self, sources, checked_by):
        """{record key: [its pages within sources]}"""
        found = {}
        for source in sorted(sources):
            key = self.source_record[source]
            if self.records[key]["checked_by"] == checked_by:
                found.setdefault(key, []).append(source)
        return found

    def cells(self, extractor, how="v2", sources=None, checked_by="assistant"):
        """One entry per record and scored field."""
        cells = []
        for key, pages in self.records_for(sources or self.pages, checked_by).items():
            said = [self.values(source, extractor, how) for source in pages]
            seen = [normalise(self.inputs[source].page) for source in pages]
            quotes = self.records[key]["quotes"]
            for field in SCORED:
                reference = normalise_value(field, self.records[key]["values"].get(field))
                proposed = merge(field, [values[field] for values in said if field in values])
                reachable = None
                if reference is not None and field in quotes:
                    reachable = any(normalise(quote) in page for quote in quotes[field] for page in seen)
                cells.append({"record": key, "field": field, "reference": reference, "proposed": proposed,
                              "outcome": outcome(proposed, reference), "reachable": reachable, "pages": pages})
        return cells

    def rebuild_agreement(self):
        """How often rebuilding v1 from a v2 run gives the stored v1 run's values."""
        same = total = 0
        for source in sorted(self.first):
            for extractor, _ in EXTRACTORS:
                stored, rebuilt = (self.values(source, extractor, how) for how in ("v1", "v1-rebuilt"))
                total += 1
                same += ({f: normalise_value(f, v) for f, v in stored.items()}
                         == {f: normalise_value(f, v) for f, v in rebuilt.items()})
        return same, total

    def removed_by_date_check(self, extractor, sources):
        """The values the date check refused, scored as if they had been kept."""
        found = []
        for source in sorted(sources):
            key = self.source_record[source]
            if self.records[key]["checked_by"] != "assistant":
                continue
            for field, entry in self.latest[source, extractor, V2]["rejected"].items():
                if entry.get("check") != "support" or field not in SCORED:
                    continue
                reference = normalise_value(field, self.records[key]["values"].get(field))
                found.append({"record": key, "field": field, "value": entry["value"], "reference": reference,
                              "quote": " ".join(str(entry.get("quote") or "").split()),
                              "outcome": outcome(normalise_value(field, entry["value"]), reference)})
        return found


def count(cells):
    n = Counter(cell["outcome"] for cell in cells)
    return [n[name] for name in OUTCOMES]


def measures(cells):
    return rates([cell["outcome"] for cell in cells])


def reachable_coverage(cells):
    return measures([cell for cell in cells if cell["reachable"]])["coverage"]


# --- writing ----------------------------------------------------------------

def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(value).replace("|", "/").replace("\n", " ") for value in row) + " |" for row in rows]
    return "\n".join(lines)


def shown(value):
    if value is None:
        return "—"
    if isinstance(value, frozenset):
        return ", ".join(sorted(value))
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return str(value)


def results_section(data):
    cells = {extractor: data.cells(extractor) for extractor, _ in EXTRACTORS}
    overall = table(
        ["Measure"] + [name for _, name in EXTRACTORS],
        [[label] + [share(measures(cells[e])[key]) for e, _ in EXTRACTORS] for label, key in (
            ("Precision: proposals that match", "precision"),
            ("Coverage: matched ÷ (matched + missed)", "coverage"),
            ("Matched out of all recorded values", "of_known"),
            ("Correct silence", "silence"))]
        + [["Coverage where the reference's quote was in the input"] + [share(reachable_coverage(cells[e])) for e, _ in EXTRACTORS]]
        + [[label] + [count(cells[e])[index] for e, _ in EXTRACTORS] for index, label in enumerate(
            ("Correct", "Wrong", "Unsupported", "Missed", "Correct silence (count)"))])
    chart = bar_chart(
        f"What happened to each of the {len(cells['pattern'])} values",
        [(label, [count(cells[e])[index] for e, _ in EXTRACTORS]) for index, label in enumerate(
            ("Correct", "Wrong", "Unsupported", "Missed", "Correct silence"))],
        [(name, colour) for (_, name), colour in zip(EXTRACTORS, (BLUE, ORANGE))])
    by_field = []
    for extractor, name in EXTRACTORS:
        rows = []
        for field in SCORED:
            some = [cell for cell in cells[extractor] if cell["field"] == field]
            known = [cell for cell in some if cell["reference"] is not None]
            quoted = sum(bool(cell["reachable"]) for cell in known)
            rows.append([f"`{field}`", len(known), quoted, *count(some),
                         share(measures(some)["precision"]), share(measures(some)["coverage"])])
        by_field.append(f"### {name}\n\n" + table(
            ["Field", "Recorded", "Quote in input", "Correct", "Wrong", "Unsupported", "Missed", "Silent",
             "Precision", "Coverage"], rows))
    return cells, overall, chart, "\n\n".join(by_field)


def date_check_section(data):
    same, total = data.rebuild_agreement()
    rows = []
    for pages, sources, versions in (("First 7", data.first, (("v1 (stored)", "v1"), ("v2", "v2"))),
                                     ("11 later", data.later, (("v1 (rebuilt)", "v1-rebuilt"), ("v2", "v2")))):
        for extractor, name in EXTRACTORS:
            for label, how in versions:
                cells = data.cells(extractor, how, sources)
                dated = [cell for cell in cells if cell["field"] in DATE_CHECKED]
                n = Counter(cell["outcome"] for cell in dated)
                rows.append([pages, name, label, n["correct"] + n["wrong"] + n["unsupported"], n["correct"],
                             n["wrong"] + n["unsupported"], share(measures(cells)["precision"]),
                             share(measures(cells)["coverage"])])
    effect = table(["Pages", "Extractor", "Version", "Date and year values proposed", "of which matched",
                    "did not match", "Precision, all fields", "Coverage, all fields"], rows)

    refused = []
    for pages, sources in (("First 7", data.first), ("11 later", data.later)):
        for extractor, name in EXTRACTORS:
            items = data.removed_by_date_check(extractor, sources)
            n = Counter(item["outcome"] for item in items)
            refused.append([pages, name, len(items), n["correct"], n["wrong"] + n["unsupported"]])
    removed = table(["Pages", "Extractor", "Values removed by the check", "would have matched",
                     "would not have matched"], refused)

    rows = []
    for pages, sources in (("First 7", data.first), ("11 later", data.later)):
        for extractor, name in EXTRACTORS:
            for version, label in ((V1, "v1"), (V2, "v2")):
                runs = [data.latest[s, extractor, version] for s in sorted(sources) if (s, extractor, version) in data.latest]
                if not runs:
                    continue
                n = Counter(entry.get("check") for run in runs for entry in run["rejected"].values())
                rows.append([pages, name, label, len(runs), *(n[check] for check, _ in CHECKS)])
    rejected = table(["Pages", "Extractor", "Version", "Runs"] + [label for _, label in CHECKS], rows)
    later = {extractor: data.removed_by_date_check(extractor, data.later) for extractor, _ in EXTRACTORS}
    listed = table(["Record", "Field", "Value removed", "Extractor's quote", "Against the reference"], [
        [item["record"], f"`{item['field']}`", item["value"], item["quote"][:90],
         "matched" if item["outcome"] == "correct" else
         "nothing recorded" if item["outcome"] == "unsupported" else "different"]
        for extractor, _ in EXTRACTORS for item in later[extractor]])
    # The owner-checked record is left out of the tables above; say how many it had.
    owner_removed = sum(
        entry.get("check") == "support"
        for source in data.pages if data.records[data.source_record[source]]["checked_by"] == "owner"
        for extractor, _ in EXTRACTORS
        for entry in data.latest[source, extractor, V2]["rejected"].values())
    return (same, total), effect, removed, rejected, later, listed, owner_removed


def cost_section(data):
    rows = []
    for extractor, name in EXTRACTORS:
        for version, label in ((V1, "v1"), (V2, "v2")):
            runs = [run for (_, e, v), run in data.latest.items() if (e, v) == (extractor, version)]
            seconds = sum(run["duration_ms"] for run in runs) / len(runs) / 1000
            tokens = [sum(run[key] or 0 for run in runs) for key in ("tokens_in", "tokens_out")]
            rows.append([name, label, len(runs), f"{seconds:.1f} s" if seconds >= 0.1 else "under 0.1 s",
                         f"{tokens[0]:,}" if tokens[0] else "—", f"{tokens[1]:,}" if tokens[1] else "—"])
    return table(["Extractor", "Version", "Pages", "Average time per page", "Tokens in", "Tokens out"], rows)


def landscape_section(published):
    total = len(published)
    funding_names = (("full", "Full"), ("partial", "Partial"), ("tuition_only", "Tuition only"), ("unknown", "Not recorded"))
    funding = Counter(row["funding_category"] for row in published)
    thai = Counter(row["open_to_thai"] for row in published)
    degrees = Counter(level for row in published for level in row["degree_levels"] or [])
    countries = Counter(code for row in published for code in set(row["countries"] or []))
    no_country = sum(not row["countries"] for row in published)
    months = Counter((row["application_deadline"].year, row["application_deadline"].month)
                     for row in published if row["application_deadline"])
    without = sum(not row["application_deadline"] for row in published)
    month_rows = [(datetime(year, month, 1).strftime("%b %Y"), n) for (year, month), n in sorted(months.items())]
    chart = bar_chart(f"Application deadlines by month ({total} published records)",
                      [(label, [n]) for label, n in month_rows] + [("No deadline recorded", [without], GREY)],
                      [("Records", BLUE)])
    parts = [
        "**Funding**\n\n" + table(["Funding", "Records"], [[name, funding[key]] for key, name in funding_names]),
        "**Open to Thai nationals**\n\n" + table(["Answer", "Records"], [
            ["Yes", thai[True]], ["No", thai[False]], ["Not recorded", thai[None]]]),
        "**Degree levels** (a record can have several)\n\n" + table(["Level", "Records"], [
            [name, degrees[key]] for key, name in (("bachelor", "Bachelor's"), ("master", "Master's"),
                                                   ("phd", "PhD"), ("master_phd", "Combined master's / PhD"))]),
        "**Study destinations** (a joint programme counts in each of its countries)\n\n" + table(
            ["Destination", "Records"],
            [[COUNTRY_NAMES.get(code, code), n] for code, n in sorted(countries.items(), key=lambda x: (-x[1], x[0]))]
            + [["Not recorded", no_country]]),
        "**Deadlines by month**\n\n![Application deadlines by month](evaluation/deadlines.svg)\n\n" + table(
            ["Month", "Records"], month_rows + [("No deadline recorded", without)]),
    ]
    return total, chart, "\n\n".join(parts)


def disagreements(data):
    parts = ["# Proposals that did not match the reference (v2)\n",
             "Every `wrong` and `unsupported` case behind [EVALUATION.md](../EVALUATION.md). "
             "A mismatch does not prove the extractor wrong: the reference is mostly an AI assistant's reading. "
             "These rows are where a person's check is worth most.\n"]
    for extractor, name in EXTRACTORS:
        rows = []
        for checked_by in ("assistant", "owner"):
            for cell in data.cells(extractor, checked_by=checked_by):
                if cell["outcome"] not in ("wrong", "unsupported"):
                    continue
                quotes = [data.latest[s, extractor, V2]["proposed"].get(cell["field"], {}).get("quote")
                          for s in cell["pages"]]
                quote = " / ".join(q for q in quotes if q)
                rows.append([cell["record"], f"`{cell['field']}`", cell["outcome"], shown(cell["proposed"]),
                             shown(cell["reference"]), checked_by, quote[:140] + ("…" if len(quote) > 140 else "")])
        parts.append(f"## {name}\n\n" + table(
            ["Record", "Field", "Case", "Proposed", "Reference", "Checked by", "Extractor's quote"], rows) + "\n")
    return "\n".join(parts)


def report(runs, published, reference, today):
    """{path under docs: text}"""
    data = Data(runs, reference)
    cells, overall, outcomes_chart, by_field = results_section(data)
    agreement, effect, removed, rejected, later_removed, later_list, owner_removed = date_check_section(data)
    first_removed = data.removed_by_date_check("ollama", data.first)
    first_matched = sum(item["outcome"] == "correct" for item in first_removed)
    total_published, deadline_chart, landscape = landscape_section(published)
    labelled = data.records_for(data.pages, "assistant")
    owned = data.records_for(data.pages, "owner")
    values = len(cells["pattern"])
    gemma, rules = measures(cells["ollama"]), measures(cells["pattern"])
    check = reference["spot_check"]
    removed_later = Counter(item["outcome"] for item in later_removed["ollama"])
    removed_total = len(later_removed["ollama"])

    owner_rows = []
    for extractor, name in EXTRACTORS:
        owner_rows.append([name, *count(data.cells(extractor, checked_by="owner"))])
    owner = table(["Extractor", "Correct", "Wrong", "Unsupported", "Missed", "Correct silence"], owner_rows)
    known = [cell for cell in cells["pattern"] if cell["reference"] is not None]
    quoted = sum(bool(cell["reachable"]) for cell in known)
    cut = sum(data.inputs[source].truncated for source in data.pages)

    silent = {name: measures(cells[name])["silence"] for name, _ in EXTRACTORS}
    summary = (
        f"For {len(labelled)} scholarships, an AI assistant had already read the official pages "
        f"({values} values: {len(SCORED)} fields each, {len(known)} of them recorded). "
        f"**Local Gemma matched {gemma['of_known'][0]} of the {len(known)} recorded values; "
        f"the pattern rules matched {rules['of_known'][0]}.** "
        f"The rules were right more often when they did answer, {share(rules['precision'])} against Gemma's "
        f"{share(gemma['precision'])}, and stayed silent more reliably where nothing is recorded "
        f"({silent['pattern'][0]} of {silent['pattern'][1]} against {silent['ollama'][0]} of {silent['ollama'][1]}).\n\n"
        f"**On new pages the date check mostly removed right answers.** On the pages it was designed on, it removed "
        f"{len(first_removed)} Gemma values and {first_matched or 'none'} of them matched the reference. On the "
        f"{len(data.later)} later pages it removed {removed_total}, and {removed_later['correct']} of them matched. "
        f"Four values is very few, but they show date formats the check had not met.\n\n"
        f"**Limits in brief:** these numbers are agreement with a stronger AI, not accuracy. One assistant wrote the "
        f"labels, the date check and this report. The owner's spot check found {check['wrong']} wrong value in "
        f"{check['answered']}. The sample is small.")

    markdown = f"""# Evaluation: how far do the extractors agree with the reviewed catalogue?

Written by `python -m evaluation.run_eval` on {today.isoformat()}. Reference values are frozen as of {reference['as_of']} (commit `{reference['commit']}`); the extraction runs are from 29 November 2026. No model was called for this report. The scoring rules were fixed before any score was computed.

## Summary

{summary}

{overall}

![What happened to each value, by extractor](evaluation/outcomes.svg)

## What was compared

- **Extractors:** rules with no AI (`pattern`) and local Gemma (`gemma4:e4b`). Both got the same input: the record's title and scheme name plus up to 6,000 characters of one official page ([EXTRACTION.md](EXTRACTION.md)). {cut} of the {len(data.pages)} pages were cut to fit.
- **Pages and records:** {len(data.pages)} saved pages covering {len(labelled) + len(owned)} records (EDISS has two pages). {len(labelled)} records were labelled by an AI assistant and make up every table here unless it says otherwise; {len(owned)} was checked by the owner and is reported on its own.
- **Fields:** {", ".join(f"`{field}`" for field in SCORED)}. `deadline_note` is free text and is not scored. Lists must match exactly, as sets.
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
- **Quote in input:** the reference often came from other pages of the same site, which the extractors never saw. The assistant's quote for a value was in the extractor's input for {quoted} of {len(known)} recorded values. The same value may be stated elsewhere in the input, so this is an approximation.

## Results by field (current version, v2)

{by_field}

[Every proposal that did not match](evaluation/disagreements.md), with the extractor's quote.

## Did the date check help?

v2 keeps an opening date or deadline only if its quote states that day, month and year, and an intake year only if its quote contains it. **It was designed after seeing the first 7 pages**, so those are not a fair test. The other {len(data.later)} pages are the fairer one (one of them is a second page of EDISS, a record also in the first set).

Only v2 was run on the later pages. v1 differs from v2 by this check alone and v2 stores what it refused, so v1 is rebuilt by restoring those values. On the first 7 pages, where both versions were really run, the rebuilt values were identical to the stored v1 values in {agreement[0]} of {agreement[1]} runs.

These two tables cover the assistant-labelled records. The owner-checked record, on the first 7 pages, had {owner_removed} more values removed.

{removed}

{effect}

### What it removed on the later pages

{later_list}

- **CYBERSURE:** the page writes "November 16th. 2026" and "January 4th. 2027". The check does not accept a full stop after "th" (with a comma it does). Both dates were right.
- **EDISS:** "12.01.2027" could mean 12 January or 1 December, so the check refuses it on purpose. The value was right.
- **Thai government science scholarship:** "2569" is the Thai (Buddhist era) year of the budget round, offered as an intake year. The reference records none; a budget year is not necessarily an intake year.

The check was left as it is. Changing it now would tune it on the very pages that test it.

### Next: v3, to be tested on pages not yet seen

A later check, `v3-date-formats`, reads "16th." forms and Thai dates and years. It was frozen in commit `4850403`, after this report's results and before any page of data batch 2 was opened ([EXTRACTION.md](EXTRACTION.md)). Because it was written from the failures above, **it is not scored on these {len(data.pages)} pages**. It will be measured on batch 2's new pages, as an unseen test, against v2 on the same answers.

Everything each guardrail refused (all fields):

{rejected}

## Typical mistakes

Read from the [list of mismatches](evaluation/disagreements.md); these are observations, not measurements.

- **"Will open" read as "open".** Gemma gave `call_status: open` for IFRoS, Manaaki and CYBERUS, recorded as upcoming. For CYBERUS the site's own pages disagreed at the time, and the page Gemma saw does invite applications.
- **Full funding from a slogan or a heading,** such as "Get Fully Funded to Change the World!" A verified quote shows the words are on the page, not that they support the value.
- **Old content on a current page.** The Thai science page mixes two years' rounds, and Gemma took dates from the earlier round.
- **The rules miss most things** because they answer only when one line states the value without ambiguity.

## Unsupported values and silence

{table(["Extractor", "Values the reference does not record", "Proposed anyway (unsupported)", "Stayed silent"], [
    [name, count(cells[e])[2] + count(cells[e])[4], count(cells[e])[2], share(measures(cells[e])["silence"])]
    for e, name in EXTRACTORS])}

"Unsupported" means the reference records nothing. Some of those may be real statements on the page that the labeller left out or chose not to record.

## The owner-checked record

{len(owned)} record with a saved page was checked by the owner, not the assistant: {", ".join(f"`{key}`" for key in owned)}. Counts only; one record supports no percentage.

{owner}

## Time and tokens

{cost_section(data)}

## What the catalogue shows

The {total_published} published records as they stood on {today.isoformat()}. This section describes a small, hand-picked catalogue, not scholarships in general.

{landscape}

## How much to trust this

- **The reference is mostly an AI's reading, not a person's.** The main numbers measure agreement with a stronger AI, not accuracy.
- **One assistant (Claude) wrote the labels, designed the date check and wrote this evaluation.** None of the three is independent of the others.
- **The owner's spot check is tiny.** {check['answered']} of {check['values']} sampled values were answered, on {check['records']} records; {check['wrong']} was wrong (DAAD, open to Thai nationals). That field is not scored here. On scored fields it covers only deadlines and funding: {check['scored_wrong']} wrong of {check['scored_answered']}. It says nothing about opening dates, degrees, countries, intake year or call status.
- **The first 7 pages are not unseen** by the date check. The rules and the prompt were written from test fixtures and not tuned on real pages.
- **Small samples.** {len(labelled)} records × {len(SCORED)} fields, and the fields of one record are not independent. No significance is claimed.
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
"""
    return {"EVALUATION.md": markdown, "evaluation/outcomes.svg": outcomes_chart,
            "evaluation/deadlines.svg": deadline_chart, "evaluation/disagreements.md": disagreements(data)}


def main():
    from catalogue import bangkok_today
    from database import engine

    reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
    runs, published = load(engine)
    for name, content in report(runs, published, reference, bangkok_today()).items():
        path = DOCS / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"Wrote docs/{name}")


if __name__ == "__main__":
    main()
