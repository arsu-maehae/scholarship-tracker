"""Offline tests for snapshots, change detection, source sync and the report.

Uses a disposable SQLite database and the fake HTTP layer: no network and no
PostgreSQL. All records are fictional.

Run from backend: python -m unittest discover -s tests -p "test_pipeline*.py" -v
"""
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from sqlalchemy import JSON, create_engine, select
from sqlalchemy.orm import Session

from extraction.run import latest_snapshot
from fake_http import Response, redirect, web
from models import Base, CatalogueSource, Scholarship, ScholarshipScheme, SourceSnapshot
from pipeline.official_page import FetchError, fetch
from pipeline.report import build_report, format_report
from pipeline.run import MAX_STORED_TEXT, SAMPLE_BYTES, RunError, compare, run, summary_line, take_snapshot
from pipeline.sources import (
    DEFAULT_FILE, SourcesError, load_file, sync, validate_manual, validate_sources,
)
from pipeline.text import content_hash

PAGE = (Path(__file__).parent / "fixtures" / "award_page.html").read_bytes()
AWARD = "https://www.example.org/award"
FUNDING = "https://www.example.org/funding"
CHECKED = date(2030, 1, 10)


def at(day, hour=3):
    """A fetch time in January 2030, in UTC."""
    return datetime(2030, 1, day, hour, tzinfo=timezone.utc)


def html(body=PAGE):
    return Response(body=body)


CHANGED_PAGE = PAGE.replace(b"EUR 1,000", b"EUR 900")


class SnapshotTests(unittest.TestCase):
    def take(self, pages, url=AWARD):
        with web(pages):
            return take_snapshot(url, fetch)

    def test_successful_snapshot(self):
        attempt = self.take({AWARD: redirect("/final"), "https://www.example.org/final": html()})
        self.assertEqual((attempt.http_status, attempt.final_url, attempt.content_type, attempt.error),
                         (200, "https://www.example.org/final", "text/html", None))
        self.assertIn("Monthly allowance | EUR 1,000", attempt.text)
        self.assertEqual(attempt.content_hash, content_hash(attempt.text))

    def test_failures_are_recorded_without_text(self):
        cases = [
            ({AWARD: Response(500)}, 500, "HTTP 500"),
            ({}, 404, "HTTP 404"),
            ({AWARD: Response(body=b"%PDF", content_type="application/pdf")}, 200,
             "Unsupported content type: application/pdf"),
            ({AWARD: TimeoutError()}, None, "TimeoutError"),
            ({AWARD: redirect("https://127.0.0.1/")}, 302, "public HTTPS"),
            ({AWARD: html(b"<body><div id='app'>Loading...</div></body>")}, 200, "Almost no visible text"),
        ]
        for pages, status, message in cases:
            with self.subTest(message=message):
                attempt = self.take(pages)
                self.assertEqual(attempt.http_status, status)
                self.assertIn(message, attempt.error)
                self.assertEqual((attempt.content_hash, attempt.text), (None, None))

    def test_too_little_text_keeps_a_sample_of_the_raw_html(self):
        shell = b"<body><div id='app'></div>\x00\xff<script src='app.js'></script></body>"
        attempt = self.take({AWARD: html(shell)})
        self.assertEqual(summary_line(attempt.error),
                         f"Almost no visible text (1 characters from {len(shell)} bytes of HTML); the page may need "
                         "JavaScript or have refused automated requests.")
        self.assertIn("<script src='app.js'>", attempt.error)
        self.assertNotIn("\x00", attempt.error)
        self.assertIsNone(attempt.content_hash)
        big = b"<body><script>" + b"x" * (3 * SAMPLE_BYTES) + b"</script>END</body>"
        error = self.take({AWARD: html(big)}).error
        self.assertIn(f"--- first {SAMPLE_BYTES} bytes of HTML ---\n<body><script>", error)
        self.assertLess(len(error), SAMPLE_BYTES + 300)
        self.assertNotIn("END", error)
        # A page with enough text keeps no raw HTML.
        self.assertIsNone(self.take({AWARD: html()}).error)

    def test_unexpected_fault_does_not_escape(self):
        def broken(_):
            raise RuntimeError("parser bug")
        self.assertEqual(take_snapshot(AWARD, broken).error, "Unexpected error (RuntimeError).")

    def test_stored_text_is_capped_but_the_hash_covers_everything(self):
        long = b"<p>" + b"word " * 60_000 + b"</p>"
        first = self.take({AWARD: html(long)})
        second = self.take({AWARD: html(long + b"<p>a change after the cap</p>")})
        self.assertEqual(len(first.text), MAX_STORED_TEXT)
        self.assertEqual(first.text, second.text)
        self.assertNotEqual(first.content_hash, second.content_hash)

    def test_compare(self):
        previous = SimpleNamespace(content_hash="a", fetched_at=at(10))
        self.assertEqual(compare("a", None, CHECKED), "baseline")
        self.assertEqual(compare("b", None, None), "baseline")
        self.assertEqual(compare("a", previous, CHECKED), "unchanged")
        # The same day as the check counts.
        self.assertEqual(compare("b", previous, CHECKED), "changed")
        # Taken before the latest check: start again from the new page.
        self.assertEqual(compare("b", previous, CHECKED + timedelta(days=1)), "baseline")
        # The day is Bangkok's: 18:00 UTC on the 9th is already the 10th there.
        evening = SimpleNamespace(content_hash="a", fetched_at=at(9, hour=18))
        self.assertEqual(compare("b", evening, CHECKED), "changed")
        morning = SimpleNamespace(content_hash="a", fetched_at=at(9, hour=3))
        self.assertEqual(compare("b", morning, CHECKED), "baseline")


class SourcesFileTests(unittest.TestCase):
    def entry(self, **changes):
        return {"source_key": "test:award", "url": FUNDING, "kind": "funding", **changes}

    def test_shipped_file_is_valid(self):
        # Format only: which pages are listed changes as sources are reviewed.
        load_file(DEFAULT_FILE)

    def test_shipped_manual_only_entries_name_a_known_record_and_a_reason(self):
        known = {record["source_key"]
                 for path in DEFAULT_FILE.parent.glob("*.json") if path != DEFAULT_FILE
                 for record in json.loads(path.read_text(encoding="utf-8-sig"))["scholarships"]}
        _, manual = load_file(DEFAULT_FILE)
        for entry in manual:
            with self.subTest(url=entry["url"]):
                self.assertTrue(entry["reason"].strip())
                self.assertIn(entry["source_key"], known)

    def test_manual_only_entries(self):
        entry = {"source_key": "test:award", "url": AWARD + "#x", "reason": "Refused with HTTP 403."}
        document = {"schema_version": 1, "sources": [], "manual_only": [entry]}
        self.assertEqual(validate_manual(document), [{**entry, "url": AWARD}])
        self.assertEqual(validate_manual({"schema_version": 1, "sources": []}), [])
        for bad in ({**entry, "reason": ""}, {**entry, "reason": "two\nlines"}, {**entry, "reason": "x" * 201},
                    {**entry, "reason": None}, {**entry, "url": "http://www.example.org/"},
                    {"source_key": "test:award", "url": AWARD}, {**entry, "kind": "primary"}):
            # The extra pages are not returned from a file with a bad manual entry either.
            for check in (validate_manual, validate_sources):
                with self.subTest(bad=bad, check=check.__name__), self.assertRaises(SourcesError):
                    check({"schema_version": 1, "sources": [], "manual_only": [bad]})
        with self.assertRaisesRegex(SourcesError, "duplicate"):
            validate_manual({"schema_version": 1, "sources": [], "manual_only": [entry, {**entry, "url": AWARD}]})

    def test_urls_are_normalised(self):
        clean = validate_sources({"schema_version": 1, "sources": [self.entry(url=FUNDING + "#fees")]})
        self.assertEqual(clean, [self.entry()])

    def test_invalid_entries(self):
        invalid = [
            self.entry(kind="primary"), self.entry(kind="news"), self.entry(url="http://www.example.org/"),
            self.entry(url="https://127.0.0.1/"), self.entry(url=None), self.entry(source_key="Not A Key"),
            {**self.entry(), "note": "extra"}, {"source_key": "test:award", "url": FUNDING}, "text",
        ]
        for entry in invalid:
            with self.subTest(entry=entry), self.assertRaises(SourcesError):
                validate_sources({"schema_version": 1, "sources": [entry]})
        with self.assertRaisesRegex(SourcesError, "duplicate"):
            validate_sources({"schema_version": 1,
                              "sources": [self.entry(), self.entry(url=FUNDING + "#x", kind="faq")]})
        for document in ([], {}, {"schema_version": 2, "sources": []}, {"schema_version": 1, "sources": {}}):
            with self.subTest(document=document), self.assertRaises(SourcesError):
                validate_sources(document)

    def test_broken_json_and_duplicate_properties(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sources.json"
            for content in ("{broken", '{"schema_version":1,"schema_version":1,"sources":[]}'):
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(SourcesError):
                    load_file(path)
            path.write_text(json.dumps({"schema_version": 1, "sources": [self.entry()]}), encoding="utf-8-sig")
            self.assertEqual(len(load_file(path)[0]), 1)


class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name in ["countries", "degree_levels", "fields_of_study"]:
            column = Scholarship.__table__.c[name]
            column.type = column.type.with_variant(JSON(none_as_null=True), "sqlite")

    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.output = []
        with Session(self.engine) as session, session.begin():
            session.add(ScholarshipScheme(id=1, name="Test", slug="test"))
            session.add(Scholarship(id=1, scheme_id=1, source_key="test:award", title="Award",
                                    review_state="published", official_url=AWARD, last_checked=CHECKED))

    def tearDown(self):
        self.engine.dispose()

    def add(self, **values):
        with Session(self.engine) as session, session.begin():
            session.add(Scholarship(scheme_id=1, title="Other", **values))

    def change_record(self, **values):
        with Session(self.engine) as session, session.begin():
            record = session.get(Scholarship, 1)
            for name, value in values.items():
                setattr(record, name, value)

    def sync(self, *extras, apply=True):
        entries = validate_sources({"schema_version": 1, "sources": list(extras)})
        return sync(self.engine, entries, apply=apply, output=self.output.append)

    def sources(self):
        with Session(self.engine) as session:
            return [(row.url, row.kind, row.active)
                    for row in session.scalars(select(CatalogueSource).order_by(CatalogueSource.id))]

    def snapshots(self):
        with Session(self.engine) as session:
            return session.scalars(select(SourceSnapshot).order_by(SourceSnapshot.id)).all()

    def record(self):
        with Session(self.engine) as session:
            return session.get(Scholarship, 1)

    def fetch_all(self, pages, day, **options):
        with web(pages):
            return run(self.engine, fetch, now=lambda: at(day), output=self.output.append, **options)

    def test_sync_previews_then_applies_once(self):
        self.add(official_url="https://www.example.org/old", review_state="archived", source_key="test:old")
        self.add(source_key="test:no-url")
        extra = {"source_key": "test:award", "url": FUNDING, "kind": "funding"}
        self.assertEqual(self.sync(extra, apply=False)["ADD"], 2)
        self.assertEqual(self.sources(), [])
        self.assertIn("PREVIEW ONLY", self.output[-1])
        self.assertEqual(self.sync(extra)["ADD"], 2)
        self.assertEqual(self.sources(), [(AWARD, "primary", True), (FUNDING, "funding", True)])
        self.assertEqual(self.sync(extra)["UNCHANGED"], 2)
        self.assertEqual(len(self.sources()), 2)

    def test_sync_retires_changed_urls_and_keeps_history(self):
        extra = {"source_key": "test:award", "url": FUNDING, "kind": "funding"}
        self.sync(extra)
        self.fetch_all({AWARD: html(), FUNDING: html()}, day=11)
        self.change_record(official_url="https://www.example.org/new")
        counts = self.sync()
        self.assertEqual((counts["ADD"], counts["DEACTIVATE"]), (1, 2))
        self.assertEqual(self.sources(), [(AWARD, "primary", False), (FUNDING, "funding", False),
                                          ("https://www.example.org/new", "primary", True)])
        self.assertEqual(len(self.snapshots()), 2)
        self.change_record(official_url=AWARD)
        counts = self.sync({**extra, "kind": "faq"})
        self.assertEqual((counts["REACTIVATE"], counts["DEACTIVATE"]), (2, 1))
        self.assertEqual(self.sources()[:2], [(AWARD, "primary", True), (FUNDING, "faq", True)])

    def test_sync_rejects_unknown_keys_and_a_repeated_primary(self):
        for extra, message in (({"source_key": "test:missing", "url": FUNDING, "kind": "faq"}, "Unknown"),
                               ({"source_key": "test:award", "url": AWARD, "kind": "faq"}, "primary")):
            with self.subTest(message=message), self.assertRaisesRegex(SourcesError, message):
                self.sync(extra)
        self.assertEqual(self.sources(), [])

    def test_manual_only_source_is_retired_not_fetched_and_reported_apart(self):
        funding = {"source_key": "test:award", "url": FUNDING, "kind": "funding"}
        manual = [{"source_key": "test:award", "url": AWARD, "reason": "Refused with HTTP 403."}]
        self.sync(funding)
        self.fetch_all({AWARD: Response(403), FUNDING: Response(404)}, day=11)

        def report():
            with Session(self.engine) as session:
                return build_report(session, date(2030, 1, 12), manual)

        # Listed before sync has run: say that it is still being fetched.
        self.assertIn("STILL FETCHED", format_report(report(), date(2030, 1, 12)))
        counts = sync(self.engine, [funding], apply=True, output=self.output.append, manual=manual)
        self.assertEqual((counts["DEACTIVATE"], counts["UNCHANGED"], counts["ADD"]), (1, 1, 0))
        self.assertIn(f"MANUAL ONLY: test:award {AWARD} (Refused with HTTP 403.)", self.output)
        self.assertEqual(self.sources(), [(AWARD, "primary", False), (FUNDING, "funding", True)])
        # Only the other page is requested; the manual page's history is kept.
        with web({}) as requests:
            run(self.engine, fetch, now=lambda: at(12), output=self.output.append)
        self.assertEqual([url for url, _ in requests], [FUNDING])
        self.assertEqual([row.source_id for row in self.snapshots()], [1, 2, 2])
        after = report()
        self.assertEqual(after["manual"], [("test:award", AWARD, "Refused with HTTP 403.", CHECKED, False)])
        self.assertEqual([row[2] for row in after["failing"]], [FUNDING])
        printed = format_report(after, date(2030, 1, 12))
        self.assertIn("Manual-only sources (check by hand): 1", printed)
        self.assertNotIn("STILL FETCHED", printed)
        # One full stop after the reason, whether or not it was written with one.
        for reason in ("Blocked", "Blocked."):
            unpunctuated = {**after, "manual": [("test:award", AWARD, reason, CHECKED, False)]}
            self.assertIn(f"test:award: Blocked. Record last checked {CHECKED}.",
                          format_report(unpunctuated, date(2030, 1, 12)))
        # Taken off the list, it is fetched again.
        self.assertEqual(self.sync(funding)["REACTIVATE"], 1)

    def test_manual_only_must_name_one_of_the_record_sources(self):
        for entry, message in (({"source_key": "test:award", "url": FUNDING, "reason": "x"}, "not one of its sources"),
                               ({"source_key": "test:missing", "url": AWARD, "reason": "x"}, "Unknown")):
            with self.subTest(message=message), self.assertRaisesRegex(SourcesError, message):
                sync(self.engine, [], apply=True, output=self.output.append, manual=[entry])
        # A page never synced gets no source row at all.
        sync(self.engine, [], apply=True, output=self.output.append,
             manual=[{"source_key": "test:award", "url": AWARD, "reason": "x"}])
        self.assertEqual(self.sources(), [])

    def test_report_and_run_show_only_the_reason_not_the_html_sample(self):
        self.sync()
        self.fetch_all({AWARD: html(b"<body><div id='secret-shell'></div></body>")}, day=11)
        with Session(self.engine) as session:
            printed = format_report(build_report(session, date(2030, 1, 12)), date(2030, 1, 12))
        self.assertIn("Almost no visible text", printed)
        for output in (printed, "\n".join(self.output)):
            self.assertNotIn("secret-shell", output)
        self.assertIn("secret-shell", self.snapshots()[0].error)

    def test_baseline_then_unchanged_then_changed(self):
        self.sync()
        self.assertEqual(self.fetch_all({AWARD: html()}, day=11)["baseline"], 1)
        self.assertIsNone(self.record().source_changed_at)
        noisy = PAGE.replace(b"abc-123", b"def-456")
        self.assertEqual(self.fetch_all({AWARD: html(noisy)}, day=12)["unchanged"], 1)
        self.assertIsNone(self.record().source_changed_at)
        self.assertEqual(self.fetch_all({AWARD: html(CHANGED_PAGE)}, day=13)["changed"], 1)
        record = self.record()
        self.assertEqual(record.source_changed_at.date(), date(2030, 1, 13))
        # A change never hides the record or claims it was checked.
        self.assertEqual((record.review_state, record.last_checked), ("published", CHECKED))
        # The flag stays until a newer check, even once the page is stable again.
        self.assertEqual(self.fetch_all({AWARD: html(CHANGED_PAGE)}, day=14)["unchanged"], 1)
        self.assertEqual(self.record().source_changed_at.date(), date(2030, 1, 13))
        self.assertEqual(len(self.snapshots()), 4)

    def test_text_is_stored_only_when_the_page_differs(self):
        self.sync()
        # first, same, failure, same, changed, same, back to the first, same after a newer check
        for day, page in ((11, html()), (12, html()), (13, Response(503)), (14, html()),
                          (15, html(CHANGED_PAGE)), (16, html(CHANGED_PAGE)), (17, html())):
            self.fetch_all({AWARD: page}, day=day)
        self.change_record(last_checked=date(2030, 1, 18))
        self.assertEqual(self.fetch_all({AWARD: html()}, day=19)["baseline"], 1)
        rows = self.snapshots()
        self.assertEqual([row.text is not None for row in rows],
                         [True, False, False, False, True, False, True, False])
        # Every successful row keeps its hash, so detection does not need the text.
        self.assertEqual([row.content_hash is not None for row in rows],
                         [True, True, False, True, True, True, True, True])
        self.assertEqual(self.fetch_all({AWARD: html(CHANGED_PAGE)}, day=20)["changed"], 1)
        # The newest stored text is the page as it is now, which extraction reads.
        with Session(self.engine) as session:
            latest = latest_snapshot(session, 1)
        self.assertEqual(latest.content_hash, self.snapshots()[-1].content_hash)
        self.assertEqual(content_hash(latest.text), latest.content_hash)

    def test_failure_is_stored_and_is_not_a_change(self):
        self.sync()
        self.fetch_all({AWARD: html()}, day=11)
        self.assertEqual(self.fetch_all({AWARD: Response(503)}, day=12)["failed"], 1)
        failed = self.snapshots()[-1]
        self.assertEqual((failed.http_status, failed.content_hash, failed.error), (503, None, "HTTP 503."))
        # Comparison skips the failure and uses the last page actually seen.
        self.assertEqual(self.fetch_all({AWARD: html()}, day=13)["unchanged"], 1)
        self.fetch_all({AWARD: Response(503)}, day=14)
        self.assertEqual(self.fetch_all({AWARD: html(CHANGED_PAGE)}, day=15)["changed"], 1)

    def test_snapshot_before_the_latest_check_is_only_a_new_baseline(self):
        self.sync()
        self.fetch_all({AWARD: html()}, day=11)
        self.change_record(last_checked=date(2030, 1, 12))
        self.assertEqual(self.fetch_all({AWARD: html(CHANGED_PAGE)}, day=13)["baseline"], 1)
        self.assertIsNone(self.record().source_changed_at)

    def test_record_never_checked_is_not_flagged(self):
        self.change_record(last_checked=None, review_state="draft")
        self.sync()
        self.fetch_all({AWARD: html()}, day=11)
        self.assertEqual(self.fetch_all({AWARD: html(CHANGED_PAGE)}, day=12)["changed"], 1)
        self.assertIsNone(self.record().source_changed_at)

    def test_dry_run_writes_nothing(self):
        self.sync()
        self.fetch_all({AWARD: html()}, day=11)
        counts = self.fetch_all({AWARD: html(CHANGED_PAGE)}, day=12, dry_run=True)
        self.assertEqual(counts["changed"], 1)
        self.assertEqual(len(self.snapshots()), 1)
        self.assertIsNone(self.record().source_changed_at)
        self.assertIn("1 records would be flagged", self.output[-1])

    def test_source_id_limit_and_inactive_sources(self):
        self.sync({"source_key": "test:award", "url": FUNDING, "kind": "funding"})
        self.assertEqual(self.fetch_all({AWARD: html()}, day=11, limit=1)["baseline"], 1)
        self.assertEqual(self.fetch_all({FUNDING: html()}, day=11, source_id=2)["baseline"], 1)
        self.assertEqual([row.source_id for row in self.snapshots()], [1, 2])
        with self.assertRaises(RunError):
            self.fetch_all({}, day=11, source_id=99)
        self.sync()  # the extra page is no longer listed
        self.assertEqual(sum(self.fetch_all({AWARD: html()}, day=12).values()), 1)
        with self.assertRaises(RunError):
            self.fetch_all({}, day=12, source_id=2)

    def test_report(self):
        self.add(source_key="test:never", review_state="draft")
        self.add(source_key="test:stale", review_state="published", last_checked=date(2029, 10, 17),
                 application_deadline=date(2030, 3, 1))
        self.add(source_key="test:recent", review_state="published", last_checked=date(2029, 10, 18),
                 application_deadline=date(2030, 3, 1))
        self.add(source_key="test:archived", review_state="archived")
        self.sync({"source_key": "test:award", "url": FUNDING, "kind": "funding"})
        self.fetch_all({AWARD: html(), FUNDING: html()}, day=11)
        for day in (12, 13, 14):
            self.fetch_all({AWARD: html(CHANGED_PAGE), FUNDING: Response(404)}, day=day)
        today = date(2030, 1, 15)
        with Session(self.engine) as session:
            report = build_report(session, today)
        self.assertEqual((report["active_sources"], report["never_fetched"]), (2, 0))
        self.assertEqual(report["failing"], [(2, "test:award", FUNDING, 3, "HTTP 404.")])
        self.assertEqual(report["changed"], [("test:award", date(2030, 1, 12))])
        # 90 days ago counts, 89 does not; never checked counts; archived never does.
        self.assertEqual(report["unchecked"], [("test:never", None), ("test:stale", date(2029, 10, 17))])
        self.assertEqual(report["no_deadline"], ["test:award"])
        printed = format_report(report, today)
        self.assertIn("(DEAD)", printed)
        self.assertIn("last checked never", printed)

    def test_robots_refusal_is_stored_like_any_failure(self):
        self.sync()

        def refused(_):
            raise FetchError("Disallowed by robots.txt.", final_url=AWARD)

        run(self.engine, refused, now=lambda: at(11), output=self.output.append)
        self.assertEqual(self.snapshots()[0].error, "Disallowed by robots.txt.")


if __name__ == "__main__":
    unittest.main()
