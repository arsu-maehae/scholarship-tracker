"""Offline tests for the evaluation: scoring, parsing and a report from made-up runs."""
from datetime import date, datetime
import json
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.freeze_reference import sheet_quotes, spot_check  # noqa: E402
from evaluation.run_eval import REFERENCE, V1, V2, Data, report  # noqa: E402
from evaluation.score import (CONFLICT, SCORED, merge, normalise_value, outcome, rates,  # noqa: E402
                              rebuild_v1, share)
from extraction.inputs import build_input  # noqa: E402


class ScoringTests(unittest.TestCase):
    def test_the_five_cases(self):
        self.assertEqual(outcome("full", "full"), "correct")
        self.assertEqual(outcome("partial", "full"), "wrong")
        self.assertEqual(outcome("full", None), "unsupported")
        self.assertEqual(outcome(None, "full"), "missed")
        self.assertEqual(outcome(None, None), "correct_silence")

    def test_lists_are_sets_that_must_match_exactly(self):
        reference = normalise_value("degree_levels", ["master", "phd"])
        self.assertEqual(outcome(normalise_value("degree_levels", ["phd", "master"]), reference), "correct")
        self.assertEqual(outcome(normalise_value("degree_levels", ["master"]), reference), "wrong")
        self.assertEqual(outcome(normalise_value("countries", ["FI", "SE", "IT"]),
                                 normalise_value("countries", ["FI", "SE"])), "wrong")
        self.assertIsNone(normalise_value("countries", []))

    def test_dates_numbers_and_unknown(self):
        same = {normalise_value("application_deadline", value)
                for value in ("2027-01-12", date(2027, 1, 12), datetime(2027, 1, 12, 15, 0), " 2027-01-12 ")}
        self.assertEqual(same, {"2027-01-12"})
        with self.assertRaises(ValueError):
            normalise_value("application_opens", "12.01.2027")
        self.assertEqual(normalise_value("intake_year", "2027"), normalise_value("intake_year", 2027))
        self.assertIsNone(normalise_value("funding_category", "unknown"))
        self.assertIsNone(normalise_value("call_status", None))

    def test_two_pages_of_one_record(self):
        self.assertIsNone(merge("call_status", []))
        self.assertEqual(merge("call_status", ["open", "open"]), "open")
        self.assertEqual(merge("countries", [["SE", "FI"], ["FI", "SE"]]), frozenset({"FI", "SE"}))
        both = merge("call_status", ["open", "closed"])
        self.assertEqual(both, CONFLICT)
        self.assertEqual((outcome(both, "open"), outcome(both, None)), ("wrong", "unsupported"))

    def test_rates_keep_their_counts(self):
        result = rates(["correct", "wrong", "unsupported", "missed", "missed", "correct_silence"])
        self.assertEqual(result["precision"], (1, 3))
        self.assertEqual(result["coverage"], (1, 3))  # the wrong answer is not in it
        self.assertEqual(result["of_known"], (1, 4))  # here it is
        self.assertEqual(result["silence"], (1, 2))
        self.assertEqual(share((1, 3)), "1/3 (33%)")
        self.assertEqual(share((0, 0)), "n/a (0 cases)")

    def test_v1_is_rebuilt_from_what_the_date_check_refused(self):
        proposed = {"call_status": {"value": "open"}, "deadline_note": {"value": "not scored"}}
        rejected = {"application_deadline": {"check": "support", "value": "2027-01-12"},
                    "intake_year": {"check": "quote", "value": 2027},
                    "countries": {"check": "value", "value": ["XXX"]}}
        self.assertEqual(rebuild_v1(proposed, rejected),
                         {"call_status": "open", "application_deadline": "2027-01-12"})

    def test_rebuilt_dates_in_the_wrong_order_are_both_dropped(self):
        rejected = {"application_opens": {"check": "support", "value": "2027-05-01"},
                    "application_deadline": {"check": "support", "value": "2027-01-01"}}
        self.assertEqual(rebuild_v1({}, rejected), {})


class ReferenceTests(unittest.TestCase):
    def test_quotes_are_read_from_a_sheet(self):
        sheet = """**My notes:**

- `countries`
  - "studies in "Hong Kong"." (https://example.org/a, fetched for review)
  - "second" (https://example.org/b, saved snapshot)
- `funding_category` left unknown: Not stated.
- `title`
  - "not a scored field" (https://example.org/a, fetched)

## How to write values
- `intake_year`
  - "after the notes" (https://example.org/a, fetched)
"""
        self.assertEqual(sheet_quotes(sheet), {"countries": ['studies in "Hong Kong".', "second"]})

    def test_spot_check_counts_only_answered_rows(self):
        text = """## A
| No. | Value | Recorded | Check at | Owner answer |
| --- | --- | --- | --- | --- |
| 1 | Deadline | none | url | yes |
| 2 | Open to Thai nationals | yes | url | **no** |

## B
| No. | Value | Recorded | Check at | Owner answer |
| --- | --- | --- | --- | --- |
| 3 | Funding | full | url | not answered |
"""
        self.assertEqual(spot_check(text), {"records": 1, "values": 3, "answered": 2, "wrong": 1,
                                            "scored_answered": 1, "scored_wrong": 0})

    def test_the_committed_reference_is_complete(self):
        reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
        for key, record in reference["records"].items():
            self.assertEqual(set(record["values"]), set(SCORED), key)
            self.assertIn(record["checked_by"], ("assistant", "owner"), key)
            if record["checked_by"] != "assistant":
                continue
            for field, value in record["values"].items():
                if normalise_value(field, value) is not None:
                    self.assertTrue(record["quotes"].get(field), f"{key} {field} has no quote")


PAGE = "Applications close on 12 January 2027. Full funding for a master's degree."


def made_up_run(number, source, key, extractor, version, proposed, rejected=None):
    return {"id": number, "extractor": extractor, "model": "test", "version": version,
            "proposed": proposed, "rejected": rejected or {}, "duration_ms": 1000, "tokens_in": 10,
            "tokens_out": 5, "input_hash": build_input("[TEST] Award", "[TEST] Scheme", PAGE).digest,
            "input_truncated": False, "started_at": number, "source_id": source, "source_key": key,
            "title": "[TEST] Award", "scheme": "[TEST] Scheme", "page": PAGE}


def made_up():
    entry = lambda value: {"value": value, "quote": "Full funding"}  # noqa: E731
    refused = {"application_deadline": {"check": "support", "value": "2027-01-12", "quote": "close | soon"}}
    runs = []
    # Source 1 was run under both versions, source 2 (the later page) only under v2.
    for source, key, versions in ((1, "test:first", (V1, V2)), (2, "test:later", (V2,)), (3, "test:owner", (V1, V2))):
        for extractor in ("pattern", "ollama"):
            for version in versions:
                said = {"funding_category": entry("full")} if extractor == "ollama" else {}
                old = {"application_deadline": entry("2027-01-12")} if version == V1 and extractor == "ollama" else {}
                no = refused if version == V2 and extractor == "ollama" else {}
                runs.append(made_up_run(len(runs) + 1, source, key, extractor, version, said | old, no))
    values = dict.fromkeys(SCORED) | {"application_deadline": "2027-01-12", "funding_category": "partial"}
    record = {"checked_by": "assistant", "values": values,
              "quotes": {"funding_category": ["Full funding"], "application_deadline": ["not on this page"]}}
    reference = {"commit": "abc", "as_of": "2030-01-01",
                 "spot_check": {"records": 1, "values": 3, "answered": 2, "wrong": 1,
                                "scored_answered": 1, "scored_wrong": 0},
                 "records": {"test:first": record, "test:later": record,
                             "test:owner": record | {"checked_by": "owner", "quotes": {}}}}
    published = [{"source_key": "test:first", "funding_category": "full", "open_to_thai": None,
                  "degree_levels": ["master"], "countries": None, "application_deadline": date(2027, 1, 12)}]
    return runs, published, reference


class ReportTests(unittest.TestCase):
    def test_pages_cells_and_reachable_quotes(self):
        runs, _, reference = made_up()
        data = Data(runs, reference)
        self.assertEqual((data.first, data.later), ({1, 3}, {2}))
        cells = data.cells("ollama")
        self.assertEqual(len(cells), 2 * len(SCORED))  # the owner's record is not among them
        by_field = {(c["record"], c["field"]): c for c in cells}
        self.assertEqual(by_field["test:first", "funding_category"]["outcome"], "wrong")
        self.assertTrue(by_field["test:first", "funding_category"]["reachable"])
        self.assertFalse(by_field["test:first", "application_deadline"]["reachable"])
        self.assertEqual(by_field["test:first", "application_deadline"]["outcome"], "missed")
        self.assertEqual(len(data.cells("ollama", checked_by="owner")), len(SCORED))
        self.assertEqual(data.rebuild_agreement(), (4, 4))
        self.assertEqual([i["outcome"] for i in data.removed_by_date_check("ollama", data.later)], ["correct"])

    def test_a_changed_input_stops_the_evaluation(self):
        runs, _, reference = made_up()
        runs[0]["page"] = PAGE + " edited"
        runs[0]["started_at"] = 10_000
        with self.assertRaises(ValueError):
            Data(runs, reference)

    def test_report_and_charts_are_written_from_the_runs(self):
        files = report(*made_up(), date(2030, 1, 2))
        self.assertEqual(set(files), {"EVALUATION.md", "evaluation/outcomes.svg", "evaluation/deadlines.svg",
                                      "evaluation/disagreements.md"})
        for name in ("evaluation/outcomes.svg", "evaluation/deadlines.svg"):
            ElementTree.fromstring(files[name])
        self.assertIn("agreement with a stronger AI, not accuracy", files["EVALUATION.md"])
        self.assertIn("close / soon", files["EVALUATION.md"])  # a pipe cannot break a table
        self.assertIn("test:first", files["evaluation/disagreements.md"])


if __name__ == "__main__":
    unittest.main()
