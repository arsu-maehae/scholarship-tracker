"""Offline tests. Uses disposable SQLite databases with ARRAY mapped to JSON.

Run from backend: python -m unittest discover -s tests -p test_import_catalogue_json.py -v
No connection to database.py or your PostgreSQL database is made.
"""
from datetime import date, datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest

from sqlalchemy import JSON, create_engine, event, select
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateTable

from models import Base, Scholarship, ScholarshipScheme
from import_catalogue_json import (
    CatalogueError, load_catalogue, no_duplicate_keys, run_import, validate_document,
)

DATA = Path(__file__).resolve().parents[1] / "data"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def document(*records):
    return {"schema_version": 1, "scholarships": list(records)}


def record(**changes):
    return {
        "source_key": "erasmus-mundus:example:2027",
        "scheme_slug": "erasmus-mundus", "title": "Example test award",
        "cycle": "2027", "countries": ["FI"], "degree_levels": ["master"],
        "fields_of_study": ["ai"], **changes,
    }


class ValidationTests(unittest.TestCase):
    def test_unknown_property_and_invalid_values(self):
        invalid = [dict(unexpected=True), dict(countries=["ZZ"]), dict(countries=["fi"]),
                   dict(degree_levels=["masters"]), dict(funding_category="free"),
                   dict(intake_year=True), dict(fields_of_study=["AI"]),
                   dict(last_checked="9999-12-31"), dict(last_checked="2026-02-30"),
                   dict(official_url="https://name:password@example.org/"),
                   dict(source_key="Capitalized"), dict(title=" "), dict(review_state="approved")]
        for changes in invalid:
            with self.subTest(changes=changes), self.assertRaises(CatalogueError):
                validate_document(document(record(**changes)))

    def test_valid_application_dates_including_past_ones(self):
        cleaned = validate_document(document(record(
            application_opens="2020-01-15", application_deadline="2020-03-01",
            deadline_note="23:59 CET")))[0]
        self.assertEqual(cleaned["application_opens"], date(2020, 1, 15))
        self.assertEqual(cleaned["application_deadline"], date(2020, 3, 1))
        self.assertEqual(cleaned["deadline_note"], "23:59 CET")
        # Same day, one date only, and explicit nulls are all acceptable.
        for changes in [dict(application_opens="2027-01-15", application_deadline="2027-01-15"),
                        dict(application_opens="2027-01-15"),
                        dict(application_deadline="2028-02-29"),
                        dict(application_opens=None, application_deadline=None, deadline_note=None),
                        dict(deadline_note="x" * 2000)]:
            with self.subTest(changes=changes):
                validate_document(document(record(**changes)))

    def test_invalid_application_dates_and_note(self):
        bad_dates = ["2027-02-30", "2027-2-3", "20270115", "15/01/2027", "2027-01-15T00:00:00",
                     " 2027-01-15", "", 20270115, "٢٠٢٧-01-15"]
        invalid = [{field: value} for field in ("application_opens", "application_deadline") for value in bad_dates]
        invalid += [dict(deadline_note=value) for value in ["", "   ", " padded ", "x" * 2001, 5]]
        for changes in invalid:
            with self.subTest(changes=changes), self.assertRaises(CatalogueError):
                validate_document(document(record(**changes)))

    def test_thai_buddhist_years_are_refused_with_the_year_to_write(self):
        # 2569 B.E. is 2026. A copied Thai year must not become a date 543 years ahead.
        for field in ("application_opens", "application_deadline"):
            with self.subTest(field=field), self.assertRaisesRegex(
                    CatalogueError, f"{field}: 2569 looks like a Thai Buddhist-era year.*2026"):
                validate_document(document(record(**{field: "2569-07-07"})))
        with self.assertRaisesRegex(CatalogueError, "intake_year: 2570 looks like a Thai Buddhist-era year.*2027"):
            validate_document(document(record(intake_year=2570)))
        # A last_checked in a Thai year is already in the future; keep it refused.
        with self.assertRaisesRegex(CatalogueError, "last_checked"):
            validate_document(document(record(last_checked="2569-07-07")))

    def test_years_outside_1900_to_2200_are_refused_everywhere(self):
        for changes in (dict(application_opens="1899-12-31"), dict(application_deadline="2201-01-01"),
                        dict(application_deadline="9999-12-31"), dict(intake_year=1899), dict(intake_year=2201)):
            with self.subTest(changes=changes), self.assertRaisesRegex(CatalogueError, "between 1900 and 2200"):
                validate_document(document(record(**changes)))
        cleaned = validate_document(document(record(
            application_opens="1900-01-01", application_deadline="2200-12-31", intake_year=2200)))[0]
        self.assertEqual((cleaned["application_opens"].year, cleaned["application_deadline"].year,
                          cleaned["intake_year"]), (1900, 2200, 2200))

    def test_valid_applicant_fields(self):
        for value in (True, False, None):
            with self.subTest(open_to_thai=value):
                cleaned = validate_document(document(record(open_to_thai=value)))[0]
                self.assertIs(cleaned["open_to_thai"], value)
        cleaned = validate_document(document(record(
            eligibility_note="x" * 2000, english_requirement="y" * 500)))[0]
        self.assertEqual((len(cleaned["eligibility_note"]), len(cleaned["english_requirement"])),
                         (2000, 500))
        validate_document(document(record(eligibility_note=None, english_requirement=None)))

    def test_invalid_applicant_fields(self):
        invalid = [dict(open_to_thai=value) for value in ("true", "false", "yes", "not stated", "", 0, 1, [], {})]
        for field, limit in (("eligibility_note", 2000), ("english_requirement", 500)):
            invalid += [{field: value} for value in ("", "   ", " padded ", "x" * (limit + 1), 6.5, True, ["IELTS"])]
        for changes in invalid:
            with self.subTest(changes=changes), self.assertRaisesRegex(CatalogueError, next(iter(changes))):
                validate_document(document(record(**changes)))

    def test_opens_after_deadline_in_one_record(self):
        with self.assertRaisesRegex(CatalogueError, "application_opens"):
            validate_document(document(record(application_opens="2027-03-02", application_deadline="2027-03-01")))

    def test_duplicate_keys_and_natural_identity(self):
        with self.assertRaises(CatalogueError):
            validate_document(document(record(), record(title="Other")))
        with self.assertRaises(CatalogueError):
            validate_document(document(record(), record(source_key="other:key")))

    def test_format_and_missing_required_fields(self):
        for value in [[], {}, {"schema_version": True, "scholarships": []},
                      document({"title": "Incomplete"})]:
            with self.subTest(value=value), self.assertRaises(CatalogueError):
                validate_document(value)

    def test_json_bom_and_duplicate_property(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalogue.json"
            path.write_text(json.dumps(document(record())), encoding="utf-8-sig")
            self.assertEqual(len(load_catalogue(path)), 1)
            path.write_text('{"schema_version":1,"schema_version":1,"scholarships":[]}', encoding="utf-8")
            with self.assertRaises(CatalogueError): load_catalogue(path)
            path.write_text('{broken', encoding="utf-8")
            with self.assertRaises(CatalogueError): load_catalogue(path)

    def test_shipped_data_files_are_valid(self):
        # Format only: counts and values change as records are verified.
        paths = [path for path in sorted(DATA.glob("*.json")) if path.name != "sources.json"]
        self.assertTrue(paths)
        for path in paths:
            with self.subTest(file=path.name):
                content = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=no_duplicate_keys)
                # A check dated today in Bangkok can still be "tomorrow" on a UTC runner.
                validate_document(content, today=date.max)


class ImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not hasattr(Scholarship, "source_key"):
            raise RuntimeError("Add Scholarship.source_key to models.py before running tests")
        # Confirm the actual model compiles for PostgreSQL before test-only type variants.
        ddl = str(CreateTable(Scholarship.__table__).compile(dialect=postgresql.dialect()))
        assert "source_key" in ddl and "UNIQUE (source_key)" in ddl
        for name in ["countries", "degree_levels", "fields_of_study"]:
            column = Scholarship.__table__.c[name]
            column.type = column.type.with_variant(JSON(none_as_null=True), "sqlite")

    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        with Session(self.engine) as session, session.begin():
            session.add(ScholarshipScheme(name="Erasmus Mundus", slug="erasmus-mundus"))
        self.output = []

    def tearDown(self):
        self.engine.dispose()

    def run_records(self, *raw, apply=False):
        return run_import(self.engine, validate_document(document(*raw)), apply=apply, output=self.output.append)

    def rows(self):
        with Session(self.engine) as session:
            return session.scalars(select(Scholarship).order_by(Scholarship.id)).all()

    def test_preview_is_read_only_and_apply_is_idempotent(self):
        self.assertEqual(self.run_records(record())["INSERT"], 1)
        self.assertEqual(self.rows(), [])
        self.run_records(record(), apply=True)
        self.assertEqual(self.run_records(record(), apply=True)["UNCHANGED"], 1)
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.rows()[0].review_state, "draft")

    def test_update_same_key_renames_same_row_and_preserves_omitted_fields(self):
        self.run_records(record(funding_category="partial"), apply=True)
        before = self.rows()[0]
        renamed = {"source_key": before.source_key, "scheme_slug": "erasmus-mundus",
                   "title": "Renamed", "cycle": "2027"}
        self.assertEqual(self.run_records(renamed)["UPDATE"], 1)
        self.assertEqual(self.rows()[0].title, before.title)
        self.run_records(renamed, apply=True)
        after = self.rows()[0]
        self.assertEqual(after.id, before.id)
        self.assertEqual(after.title, "Renamed")
        self.assertEqual(after.funding_category, "partial")
        self.assertEqual(after.countries, ["FI"])

    def test_legacy_adoption_preserves_database_id(self):
        self.run_records(record(), apply=True)
        before = self.rows()[0]
        with Session(self.engine) as session, session.begin():
            session.get(Scholarship, before.id).source_key = None
        self.assertEqual(self.run_records(record())["ADOPT"], 1)
        self.assertIsNone(self.rows()[0].source_key)
        self.run_records(record(), apply=True)
        self.assertEqual(self.rows()[0].id, before.id)
        self.assertEqual(self.rows()[0].source_key, record()["source_key"])
        self.assertEqual(len(self.rows()), 1)

    def test_ambiguous_legacy_matches_are_rejected(self):
        with Session(self.engine) as session, session.begin():
            scheme_id = session.scalar(select(ScholarshipScheme.id))
            session.add_all([Scholarship(scheme_id=scheme_id, title=record()["title"], cycle="2027") for _ in range(2)])
        with self.assertRaises(CatalogueError): self.run_records(record(), apply=True)
        self.assertTrue(all(row.source_key is None for row in self.rows()))

    def test_changed_key_cannot_duplicate_same_identity(self):
        self.run_records(record(), apply=True)
        with self.assertRaises(CatalogueError):
            self.run_records(record(source_key="different:key"), apply=True)
        self.assertEqual(len(self.rows()), 1)

    def test_missing_scheme_leaves_all_records_unchanged(self):
        with self.assertRaises(CatalogueError):
            self.run_records(record(), record(source_key="missing:key", title="Other", scheme_slug="missing"), apply=True)
        self.assertEqual(self.rows(), [])

    def test_publication_requires_source_and_checked_date(self):
        with self.assertRaises(CatalogueError): self.run_records(record(review_state="published"), apply=True)
        self.run_records(record(review_state="published", official_url="https://example.org/award", last_checked="2026-01-01"), apply=True)
        self.assertEqual(self.rows()[0].review_state, "published")
        self.run_records(record(review_state="needs_review"), apply=True)
        self.assertEqual(self.rows()[0].review_state, "needs_review")

    def test_stale_research_is_rejected(self):
        self.run_records(record(last_checked="2026-01-02"), apply=True)
        with self.assertRaises(CatalogueError):
            self.run_records(record(last_checked="2026-01-01", funding_category="partial"), apply=True)
        self.assertEqual(self.rows()[0].last_checked, date(2026, 1, 2))

    def test_explicit_null_clears_optional_field(self):
        self.run_records(record(description="Old note"), apply=True)
        self.run_records(record(description=None), apply=True)
        self.assertIsNone(self.rows()[0].description)

    def application_dates(self):
        row = self.rows()[0]
        return row.application_opens, row.application_deadline, row.deadline_note

    def test_new_record_without_application_dates_stores_nulls(self):
        self.run_records(record(), apply=True)
        self.assertEqual(self.application_dates(), (None, None, None))

    def test_opens_after_deadline_after_merging_with_existing_row(self):
        self.run_records(record(application_deadline="2027-03-01"), apply=True)
        with self.assertRaisesRegex(CatalogueError, "application_opens"):
            self.run_records(record(application_opens="2027-03-02"), apply=True)
        self.assertEqual(self.application_dates(), (None, date(2027, 3, 1), None))
        # The other direction: a new deadline earlier than the stored opening date.
        self.run_records(record(application_opens="2027-01-01"), apply=True)
        with self.assertRaisesRegex(CatalogueError, "application_opens"):
            self.run_records(record(application_deadline="2026-12-31"), apply=True)
        self.assertEqual(self.application_dates(), (date(2027, 1, 1), date(2027, 3, 1), None))
        # Clearing the old deadline in the same update makes a later opening date valid.
        self.run_records(record(application_opens="2027-04-01", application_deadline=None), apply=True)
        self.assertEqual(self.application_dates(), (date(2027, 4, 1), None, None))

    def test_omitted_application_dates_are_preserved(self):
        self.run_records(record(application_opens="2027-01-01", application_deadline="2027-03-01",
                                deadline_note="23:59 CET"), apply=True)
        self.assertEqual(self.run_records(record(), apply=True)["UNCHANGED"], 1)
        self.assertEqual(self.application_dates(), (date(2027, 1, 1), date(2027, 3, 1), "23:59 CET"))

    def test_explicit_null_clears_application_dates(self):
        full = record(application_opens="2027-01-01", application_deadline="2027-03-01", deadline_note="23:59 CET")
        self.run_records(full, apply=True)
        self.assertEqual(self.run_records(full)["UNCHANGED"], 1)
        cleared = record(application_opens=None, application_deadline=None, deadline_note=None)
        self.assertEqual(self.run_records(cleared, apply=True)["UPDATE"], 1)
        self.assertEqual(self.application_dates(), (None, None, None))

    def applicant_fields(self):
        row = self.rows()[0]
        return row.open_to_thai, row.eligibility_note, row.english_requirement

    def test_new_record_without_applicant_fields_stays_unknown(self):
        self.run_records(record(), apply=True)
        self.assertEqual(self.applicant_fields(), (None, None, None))

    def test_omitted_applicant_fields_are_preserved(self):
        for value in (True, False):
            with self.subTest(open_to_thai=value):
                self.run_records(record(open_to_thai=value, eligibility_note="As the page says",
                                        english_requirement="IELTS 6.5"), apply=True)
                self.assertEqual(self.run_records(record(), apply=True)["UNCHANGED"], 1)
                self.assertEqual(self.applicant_fields(), (value, "As the page says", "IELTS 6.5"))

    def test_explicit_null_clears_applicant_fields(self):
        # False is an answer: clearing it back to unknown must count as a change.
        full = record(open_to_thai=False, eligibility_note="As the page says", english_requirement="IELTS 6.5")
        self.run_records(full, apply=True)
        self.assertEqual(self.run_records(full)["UNCHANGED"], 1)
        cleared = record(open_to_thai=None, eligibility_note=None, english_requirement=None)
        self.output.clear()
        self.assertEqual(self.run_records(cleared)["UPDATE"], 1)
        self.assertIn("  open_to_thai: false -> null", self.output)
        self.assertEqual(self.applicant_fields()[0], False)  # preview only
        self.run_records(cleared, apply=True)
        self.assertEqual(self.applicant_fields(), (None, None, None))

    def checked(self):
        row = self.rows()[0]
        return row.checked_by, row.last_checked

    def test_checked_by_values(self):
        for value in ("owner", "assistant", None):
            with self.subTest(value=value):
                self.assertEqual(validate_document(document(record(checked_by=value)))[0]["checked_by"], value)
        for value in ("ai", "Assistant", "", "  owner", True, 1, ["owner"]):
            with self.subTest(value=value), self.assertRaisesRegex(CatalogueError, "checked_by"):
                validate_document(document(record(checked_by=value)))

    def test_checked_by_is_unknown_for_new_records_preserved_and_cleared(self):
        self.run_records(record(), apply=True)
        self.assertEqual(self.checked(), (None, None))
        self.run_records(record(checked_by="assistant", last_checked="2026-01-02"), apply=True)
        self.assertEqual(self.run_records(record(), apply=True)["UNCHANGED"], 1)
        # The same date again is not a new check.
        self.assertEqual(self.run_records(record(last_checked="2026-01-02"), apply=True)["UNCHANGED"], 1)
        self.run_records(record(checked_by=None), apply=True)
        self.assertEqual(self.checked(), (None, date(2026, 1, 2)))

    def test_assistant_check_needs_its_date(self):
        with self.assertRaisesRegex(CatalogueError, "last_checked"):
            self.run_records(record(checked_by="assistant"), apply=True)
        self.assertEqual(self.rows(), [])
        self.run_records(record(checked_by="assistant", last_checked="2026-01-02"), apply=True)
        with self.assertRaisesRegex(CatalogueError, "last_checked"):
            self.run_records(record(last_checked=None), apply=True)

    def test_new_check_date_on_an_assistant_record_must_say_who(self):
        self.run_records(record(checked_by="assistant", last_checked="2026-01-02"), apply=True)
        with self.assertRaisesRegex(CatalogueError, "checked_by"):
            self.run_records(record(last_checked="2026-01-05"), apply=True)
        self.assertEqual(self.checked(), ("assistant", date(2026, 1, 2)))
        self.run_records(record(last_checked="2026-01-05", checked_by="owner"), apply=True)
        self.assertEqual(self.checked(), ("owner", date(2026, 1, 5)))
        # An owner record needs nothing extra for a new date.
        self.run_records(record(last_checked="2026-01-06"), apply=True)
        self.assertEqual(self.checked(), ("owner", date(2026, 1, 6)))

    def flag_source_change(self, detected):
        """A published record checked on 10 January 2026, flagged as the pipeline would."""
        published = record(review_state="published", official_url="https://example.org/award",
                           last_checked="2026-01-10")
        self.run_records(published, apply=True)
        with Session(self.engine) as session, session.begin():
            session.scalars(select(Scholarship)).one().source_changed_at = detected
        return published

    def test_newer_check_on_or_after_the_change_clears_it(self):
        for checked in ("2026-01-15", "2026-01-20"):
            with self.subTest(checked=checked):
                published = self.flag_source_change(datetime(2026, 1, 15, 3, tzinfo=timezone.utc))
                newer = {**published, "last_checked": checked}
                self.output.clear()
                self.assertEqual(self.run_records(newer)["UPDATE"], 1)
                self.assertTrue(any("source_changed_at:" in line and "-> null" in line for line in self.output))
                self.assertIsNotNone(self.rows()[0].source_changed_at)  # preview only
                self.run_records(newer, apply=True)
                self.assertIsNone(self.rows()[0].source_changed_at)
                self.tearDown()
                self.setUp()

    def test_check_that_cannot_have_seen_the_change_keeps_it(self):
        published = self.flag_source_change(datetime(2026, 1, 15, 3, tzinfo=timezone.utc))
        without_date = {key: value for key, value in published.items() if key != "last_checked"}
        for changes in (published,  # the same check as before
                        {**published, "last_checked": "2026-01-14"},  # newer, but before the change
                        {**without_date, "funding_category": "partial"},
                        {**published, "last_checked": None, "review_state": "draft"}):
            with self.subTest(changes=changes):
                self.run_records(changes, apply=True)
                self.assertIsNotNone(self.rows()[0].source_changed_at)

    def test_change_day_is_the_bangkok_day(self):
        # 18:00 UTC on 14 January is already 15 January in Bangkok.
        published = self.flag_source_change(datetime(2026, 1, 14, 18, tzinfo=timezone.utc))
        self.run_records({**published, "last_checked": "2026-01-14"}, apply=True)
        self.assertIsNotNone(self.rows()[0].source_changed_at)
        self.run_records({**published, "last_checked": "2026-01-15"}, apply=True)
        self.assertIsNone(self.rows()[0].source_changed_at)

    def test_catalogue_files_cannot_set_the_change_time(self):
        with self.assertRaisesRegex(CatalogueError, "unknown properties"):
            validate_document(document(record(source_changed_at=None)))

    def test_array_reordering_is_not_a_change(self):
        self.run_records(record(countries=["FI", "SE"]), apply=True)
        self.assertEqual(self.run_records(record(countries=["SE", "FI"]))["UNCHANGED"], 1)

    def test_database_error_rolls_back_entire_batch(self):
        calls = [0]
        def fail_second_insert(connection, cursor, statement, parameters, context, many):
            if statement.startswith("INSERT INTO scholarships"):
                calls[0] += 1
                if calls[0] == 2:
                    raise IntegrityError(statement, parameters, Exception("injected failure"))
        event.listen(self.engine, "before_cursor_execute", fail_second_insert)
        try:
            with self.assertRaises(IntegrityError):
                self.run_records(record(), record(source_key="example:second", title="Second"), apply=True)
        finally:
            event.remove(self.engine, "before_cursor_execute", fail_second_insert)
        self.assertEqual(self.rows(), [])

    def test_five_existing_records_are_adopted_without_duplication(self):
        records = load_catalogue(FIXTURES / "test_catalogue.json")
        with Session(self.engine) as session, session.begin():
            for slug in {r["scheme_slug"] for r in records}:
                session.add(ScholarshipScheme(name=slug, slug=slug))
        run_import(self.engine, records, apply=True, output=lambda _: None)
        before_ids = [r.id for r in self.rows()]
        with Session(self.engine) as session, session.begin():
            for row in session.scalars(select(Scholarship)):
                row.source_key = None
        counts = run_import(self.engine, records, apply=True, output=lambda _: None)
        self.assertEqual(counts["ADOPT"], 5)
        self.assertEqual([r.id for r in self.rows()], before_ids)
        self.assertEqual(run_import(self.engine, records, apply=True, output=lambda _: None)["UNCHANGED"], 5)


if __name__ == "__main__":
    unittest.main()
