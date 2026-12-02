"""v3-date-formats: what the date check accepts and refuses. Written before the check.

All text is made up. The years are 2030 (Thai Buddhist era 2573). Nothing here is
taken from a stored page, and no page of data batch 2 had been opened.
"""
from datetime import date
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from extraction import PROMPT_VERSION, checks, support  # noqa: E402
from extraction.checks import check_proposals, normalise  # noqa: E402
from extraction.compare import as_v2  # noqa: E402
from extraction.support_v3 import states_date, states_year  # noqa: E402

IDENTITY = {"source_key": "test:dates", "scheme_slug": "test", "title": "[TEST] Award", "cycle": None}
MARCH_3 = date(2030, 3, 3)


def states(quote, wanted=MARCH_3):
    page = normalise(quote)
    return states_date(page, page, wanted)


def year_stated(quote, year=2030):
    page = normalise(quote)
    return states_year(page, page, year)


class AcceptedDates(unittest.TestCase):
    def check_all(self, texts, wanted=MARCH_3):
        for text in texts:
            with self.subTest(text=text):
                self.assertTrue(states(f"Apply by {text} please.", wanted))

    def test_a_full_stop_after_the_ordinal(self):
        self.check_all(["March 3rd. 2030", "Mar 3rd. 2030", "March the 3rd. 2030", "3rd. March 2030",
                        "3rd. of March 2030"])
        self.check_all(["November 16th. 2030", "16th. November 2030"], date(2030, 11, 16))
        self.check_all(["January 1st. 2030"], date(2030, 1, 1))
        self.check_all(["March 22nd. 2030"], date(2030, 3, 22))

    def test_buddhist_era_years_in_full_dates(self):
        self.check_all(["3 March 2573", "March 3, 2573", "3 March B.E. 2573", "3 March BE 2573",
                        "March 3, B.E. 2573", "03/03/2573", "3.3.2573", "2573-03-03"])
        # 29 February exists in 2028 (B.E. 2571), though 2571 itself is not a leap year.
        self.check_all(["29 February 2571", "29/02/2571"], date(2028, 2, 29))

    def test_thai_month_names(self):
        full = ("มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม",
                "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม")
        short = ("ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค.")
        for month, (long_name, abbreviation) in enumerate(zip(full, short), 1):
            for name in (long_name, abbreviation):
                self.check_all([f"15 {name} 2573", f"15 {name} พ.ศ. 2573"], date(2030, month, 15))

    def test_thai_writing_habits(self):
        self.check_all(["วันที่ 3 มีนาคม 2573", "3มีนาคม2573", "3 มีนาคม พ.ศ.2573", "3 มีนาคม พุทธศักราช 2573",
                        "3 มีนาคม ค.ศ. 2030", "3 มีนาคม 2030"])

    def test_thai_digits(self):
        self.check_all(["๓ มีนาคม ๒๕๗๓", "๓ มี.ค. ๒๕๗๓", "วันที่ ๓ มีนาคม พ.ศ. ๒๕๗๓", "๐๓/๐๓/๒๕๗๓", "3 มีนาคม ๒๕๗๓"])

    def test_only_the_date_written_in_full_in_a_range(self):
        self.check_all(["1 - 3 มีนาคม 2573", "ตั้งแต่ 1 กุมภาพันธ์ 2573 ถึง 3 มีนาคม 2573"])
        self.assertFalse(states("1 - 3 มีนาคม 2573", date(2030, 3, 1)))

    def test_the_forms_v2_accepted_still_work(self):
        self.check_all(["3 March 2030", "3rd of March, 2030", "03-Mar-2030", "March 3, 2030", "2030-03-03",
                        "03/03/2030"])


class RefusedDates(unittest.TestCase):
    def check_none(self, texts, wanted=MARCH_3):
        for text in texts:
            with self.subTest(text=text, wanted=wanted):
                self.assertFalse(states(f"Apply by {text} please.", wanted))

    def test_a_numeric_date_that_reads_two_ways(self):
        for wanted in (date(2030, 1, 12), date(2030, 12, 1)):
            self.check_none(["12.01.2030", "12/01/2573", "๑๒/๐๑/๒๕๗๓"], wanted)

    def test_a_thai_year_left_unconverted(self):
        self.check_none(["3 March 2573", "03/03/2573", "2573-03-03", "3 มีนาคม 2573", "3 มีนาคม พ.ศ. 2573"],
                        date(2573, 3, 3))

    def test_a_two_digit_or_missing_year(self):
        self.check_none(["3 มี.ค. 73", "3 มีนาคม", "3 March", "March 3rd.", "๓ มี.ค. ๗๓"])

    def test_a_full_stop_without_an_ordinal(self):
        # "page 16. November 2030" must not read as 16 November.
        self.check_none(["3. March 2030", "March 3. 2030"])

    def test_another_day_month_or_year(self):
        self.check_none(["13 มีนาคม 2573", "3 เมษายน 2573", "3 มีนาคม 2574", "March 13th. 2030", "3 ม.ค. 2573"])

    def test_an_era_word_that_does_not_fit(self):
        self.check_none(["3 March will be 2030", "3 March be 2030"])


class IntakeYear(unittest.TestCase):
    def test_a_buddhist_year_after_an_era_marker_or_academic_year(self):
        for text in ("Intake B.E. 2573", "Intake BE 2573", "รุ่น พ.ศ. 2573", "ปีการศึกษา 2573", "ปีการศึกษา พ.ศ. 2573",
                     "ประจำปีการศึกษา 2573", "ปีการศึกษา ๒๕๗๓", "ปีการศึกษา 2573-2574", "พุทธศักราช 2573"):
            with self.subTest(text=text):
                self.assertTrue(year_stated(text))

    def test_a_budget_or_annual_round_year_is_not_an_intake_year(self):
        for text in ("ปีงบประมาณ 2573", "ปีงบประมาณ พ.ศ. 2573", "ประจำปีงบประมาณ พ.ศ. 2573", "ประจำปี 2573",
                     "ประจำปี พ.ศ. 2573", "ประจำปี ๒๕๗๓", "Fiscal year B.E. 2573", "budget year (B.E. 2573)",
                     "FY B.E. 2573", "FY2573"):
            with self.subTest(text=text):
                self.assertFalse(year_stated(text))

    def test_a_buddhist_year_without_a_marker(self):
        for text in ("2573", "รุ่นที่ 2573", "2573 baht", "Reference 125730"):
            with self.subTest(text=text):
                self.assertFalse(year_stated(text))

    def test_a_thai_year_left_unconverted(self):
        for text in ("ปีการศึกษา 2573", "พ.ศ. 2573", "2573"):
            with self.subTest(text=text):
                self.assertFalse(year_stated(text, 2573))

    def test_gregorian_years_are_treated_as_before(self):
        for text in ("The 2030 intake.", "Academic years 2030-32", "ปีการศึกษา 2030"):
            with self.subTest(text=text):
                self.assertTrue(year_stated(text))
        self.assertFalse(year_stated("The 2029 intake."))

    def test_the_marker_must_be_inside_the_quote(self):
        page = normalise("ปีการศึกษา 2573")
        self.assertFalse(states_year(page, "2573", 2030))
        self.assertTrue(states_year(page, page, 2030))


class ThroughTheGuardrails(unittest.TestCase):
    def kept(self, field, value, quote):
        proposed, _ = check_proposals({field: {"value": value, "quote": quote}}, quote, IDENTITY)
        return field in proposed

    def test_the_version_and_the_check_in_use(self):
        self.assertEqual(PROMPT_VERSION, "v3-date-formats")
        self.assertTrue(self.kept("application_deadline", "2030-03-03", "ปิดรับสมัคร ๓ มีนาคม ๒๕๗๓"))
        self.assertTrue(self.kept("intake_year", 2030, "ปีการศึกษา 2573"))

    def test_an_unconverted_thai_year_is_never_kept(self):
        # Which guardrail refuses it may change; that it is refused may not.
        self.assertFalse(self.kept("application_deadline", "2573-03-03", "Apply by 03/03/2573"))
        self.assertFalse(self.kept("intake_year", 2573, "ปีการศึกษา 2573"))

    def test_v2_is_kept_unchanged_for_comparison(self):
        page = "Apply by March 3rd. 2030"
        self.assertFalse(support.states_date(page, page, MARCH_3))
        self.assertTrue(states_date(page, page, MARCH_3))


PAGE = ("Applications open March 3rd. 2030. Deadline: 15 April 2030. ปีการศึกษา 2573. "
        "Old round closed 12.01.2030. Results May 2nd. 2030.")


def answer(opens="2030-03-03", deadline="2030-04-15", opens_quote="Applications open March 3rd. 2030."):
    return {"application_opens": {"value": opens, "quote": opens_quote},
            "application_deadline": {"value": deadline, "quote": "Deadline: 15 April 2030."},
            "intake_year": {"value": 2030, "quote": "ปีการศึกษา 2573."},
            "call_status": {"value": "open", "quote": "Applications open"}}


class Comparison(unittest.TestCase):
    """What v2 would have kept must be readable from a stored v3 run."""

    def same_as_running_v2(self, given):
        proposed, rejected = check_proposals(given, PAGE, IDENTITY)
        with patch.object(checks, "states_date", support.states_date), \
                patch.object(checks, "states_year", support.states_year):
            old, _ = check_proposals(given, PAGE, IDENTITY)
        self.assertEqual(as_v2(proposed, rejected, PAGE), {field: item["value"] for field, item in old.items()})
        return proposed, old

    def test_a_value_only_v3_accepts(self):
        proposed, old = self.same_as_running_v2(answer())
        self.assertIn("application_opens", proposed)
        self.assertNotIn("application_opens", old)
        self.assertNotIn("intake_year", old)
        self.assertIn("call_status", old)

    def test_dates_in_the_wrong_order_under_v3_only(self):
        # v3 reads both dates and drops the pair; v2 cannot read the first, so keeps the deadline.
        proposed, old = self.same_as_running_v2(answer(opens="2030-05-02", opens_quote="Results May 2nd. 2030."))
        self.assertNotIn("application_deadline", proposed)
        self.assertIn("application_deadline", old)


if __name__ == "__main__":
    unittest.main()
