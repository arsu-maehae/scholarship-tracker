"""Offline tests for the deadline calendar file. All records here are fictional.

Run from backend: python -m unittest discover -s tests -p test_deadline_ics.py -v
"""
from datetime import date, datetime, timedelta, timezone
import unittest

from deadline_ics import CONFIRM, build_calendar, file_name

NOW = datetime(2030, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


def calendar(**changes):
    return build_calendar(**{
        "scholarship_id": 7, "source_key": "test:award:2030", "title": "Test award",
        "deadline": date(2030, 6, 15), "deadline_note": "23:59 Bangkok time",
        "official_url": "https://example.org/award", "now": NOW, **changes,
    })


def unfolded(text):
    return text.replace("\r\n ", "").split("\r\n")[:-1]


def properties(text):
    return dict(line.split(":", 1) for line in unfolded(text))


class CalendarTests(unittest.TestCase):
    def test_structure(self):
        text = calendar()
        self.assertTrue(text.endswith("END:VCALENDAR\r\n"))
        # Every line break is CRLF.
        self.assertNotIn("\n", text.replace("\r\n", ""))
        self.assertNotIn("\r", text.replace("\r\n", ""))
        lines = unfolded(text)
        self.assertEqual([line for line in lines if line.startswith(("BEGIN:", "END:"))],
                         ["BEGIN:VCALENDAR", "BEGIN:VEVENT", "END:VEVENT", "END:VCALENDAR"])
        values = properties(text)
        self.assertEqual(values["VERSION"], "2.0")
        self.assertIn("PRODID", values)
        self.assertEqual(values["UID"], "deadline-test:award:2030@scholarship-tracker")
        self.assertEqual(values["DTSTAMP"], "20300102T030405Z")
        self.assertEqual(values["DTSTART;VALUE=DATE"], "20300615")
        self.assertEqual(values["DTEND;VALUE=DATE"], "20300616")
        self.assertEqual(values["SUMMARY"], "Deadline: Test award")
        self.assertEqual(values["DESCRIPTION"],
                         f"23:59 Bangkok time\\nOfficial page: https://example.org/award\\n{CONFIRM}")
        self.assertEqual(values["URL"], "https://example.org/award")

    def test_end_date_crosses_month_and_year(self):
        for day, end in ((date(2030, 12, 31), "20310101"), (date(2028, 2, 28), "20280229")):
            with self.subTest(day=day):
                self.assertEqual(properties(calendar(deadline=day))["DTEND;VALUE=DATE"], end)
        self.assertNotIn("DTEND", calendar(deadline=date.max))

    def test_stamp_is_converted_to_utc(self):
        bangkok = datetime(2030, 1, 2, 10, 4, 5, tzinfo=timezone(timedelta(hours=7)))
        self.assertEqual(properties(calendar(now=bangkok))["DTSTAMP"], "20300102T030405Z")

    def test_escaping(self):
        values = properties(calendar(
            title="Award, round 1; part\\two", deadline_note="First, line;\r\nsecond\nthird\rfourth",
            official_url="https://example.org/a?b=1,2;c=3"))
        self.assertEqual(values["SUMMARY"], "Deadline: Award\\, round 1\\; part\\\\two")
        self.assertTrue(values["DESCRIPTION"].startswith("First\\, line\\;\\nsecond\\nthird\\nfourth\\n"))
        self.assertIn("https://example.org/a?b=1\\,2\\;c=3", values["DESCRIPTION"])
        # The URL property is a URI, so it is left as it is.
        self.assertEqual(values["URL"], "https://example.org/a?b=1,2;c=3")

    def test_recorded_text_cannot_add_lines(self):
        text = calendar(title="Award\r\nEND:VEVENT", deadline_note="x\nBEGIN:VEVENT\x00\x07",
                        official_url="https://example.org/\r\nATTENDEE:someone")
        lines = unfolded(text)
        self.assertEqual(lines.count("BEGIN:VEVENT"), 1)
        self.assertEqual(lines.count("END:VEVENT"), 1)
        self.assertFalse([line for line in lines if line.startswith("ATTENDEE")])
        self.assertNotIn("\x00", text)
        self.assertNotIn("\x07", text)

    def test_long_lines_are_folded_by_octets_without_splitting_characters(self):
        # Thai characters take three bytes each; the emoji takes four.
        title = "ทุนการศึกษา " * 20 + "\U0001F393" * 30
        note = "a" * 400
        text = calendar(title=title, deadline_note=note)
        for line in text.split("\r\n"):
            self.assertLessEqual(len(line.encode("utf-8")), 75, line)
        self.assertEqual(text.encode("utf-8").decode("utf-8"), text)
        values = properties(text)
        self.assertEqual(values["SUMMARY"], f"Deadline: {title}")
        self.assertTrue(values["DESCRIPTION"].startswith(note + "\\n"))

    def test_line_of_exactly_75_octets_is_not_folded(self):
        for length, folded in ((75 - len("SUMMARY:Deadline: "), False), (76 - len("SUMMARY:Deadline: "), True)):
            with self.subTest(length=length):
                self.assertEqual("\r\n " in calendar(title="t" * length).split("SUMMARY:")[1].split("DESCRIPTION:")[0], folded)

    def test_missing_note_and_url(self):
        text = calendar(deadline_note=None, official_url=None)
        self.assertEqual(properties(text)["DESCRIPTION"], CONFIRM)
        self.assertNotIn("URL:", text)

    def test_uid_does_not_change_with_time_or_corrected_facts(self):
        first = properties(calendar())["UID"]
        later = properties(calendar(now=datetime(2031, 1, 1, tzinfo=timezone.utc), title="Corrected",
                                    deadline=date(2030, 7, 1), scholarship_id=99))["UID"]
        self.assertEqual(first, later)
        self.assertEqual(properties(calendar(source_key=None))["UID"], "deadline-id-7@scholarship-tracker")

    def test_file_name_is_plain_ascii(self):
        self.assertEqual(file_name("test:award/phd:2030", 7), "deadline-test-award-phd-2030.ics")
        self.assertEqual(file_name(None, 7), "deadline-7.ics")
        self.assertEqual(file_name('x"\r\nทุน', 7), "deadline-x.ics")


if __name__ == "__main__":
    unittest.main()
