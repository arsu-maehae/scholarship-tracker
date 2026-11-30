"""Integration checks against an explicitly configured, empty disposable PostgreSQL database.

Run separately from the SQLite unit suite. The test never drops or clears tables.
It loads only the fictional records in tests/fixtures, never the files in data/,
so correcting real scholarship facts cannot change its results.
"""
import os
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.orm import Session

if os.environ.get("POSTGRES_DB") != "scholarship_tracker_test":
    raise RuntimeError("Set POSTGRES_DB=scholarship_tracker_test for a disposable test database")

from database import engine
from extraction.providers import Reply
from extraction.review import review
from extraction.run import Pattern, run as run_extraction
from import_catalogue_json import load_catalogue, run_import, validate_document
from models import CatalogueSource, ExtractionRun, Scholarship, ScholarshipScheme, SourceSnapshot
from pipeline.official_page import FetchError, Page
from pipeline.report import build_report
from pipeline.run import run
from pipeline.sources import sync, validate_sources
import catalogue
import tracker
from main import app as api_app

# Fixed "today" for deadline checks, so the results never depend on the clock.
TODAY = date(2030, 6, 15)

FIXTURES = Path(__file__).resolve().parent / "fixtures"

SEARCH_DEFAULTS = dict(
    q=None, country=None, degree=None, field=None, include_unknown_fields=False, funding=None,
    open_to_thai=False, include_unstated_eligibility=False,
    scheme=None, intake_year=None, closing_within_days=None, hide_past_deadlines=False,
    sort="relevance", limit=20, offset=0,
)


def search(**changes):
    return catalogue.search_scholarships(**(SEARCH_DEFAULTS | changes))


class PostgreSQLIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if engine.dialect.name != "postgresql":
            raise RuntimeError("PostgreSQL is required")
        if inspect(engine).get_table_names():
            raise RuntimeError("Test database must be empty; no tables will be removed")
        command.upgrade(Config("alembic.ini"), "head")
        cls.records = load_catalogue(FIXTURES / "test_catalogue.json")
        with Session(engine) as session, session.begin():
            for slug in sorted({item["scheme_slug"] for item in cls.records}):
                session.add(ScholarshipScheme(name=slug, slug=slug))

    def test_fresh_migrations_and_import(self):
        quiet = lambda _: None
        counts = run_import(engine, self.records, output=quiet)
        self.assertEqual(counts, {"INSERT": 5, "ADOPT": 0, "UPDATE": 0, "UNCHANGED": 0})
        with Session(engine) as session:
            self.assertEqual(session.scalars(select(Scholarship)).all(), [])
        self.assertEqual(run_import(engine, self.records, apply=True, output=quiet)["INSERT"], 5)
        self.assertEqual(run_import(engine, self.records, output=quiet)["UNCHANGED"], 5)
        with Session(engine) as session:
            before = [(row.id, row.source_key) for row in session.scalars(select(Scholarship).order_by(Scholarship.id))]
        self.assertEqual(run_import(engine, self.records, apply=True, output=quiet)["UNCHANGED"], 5)
        with Session(engine) as session:
            self.assertEqual([(row.id, row.source_key) for row in session.scalars(select(Scholarship).order_by(Scholarship.id))], before)

        self.check_head_schema()
        self.check_catalogue_search()

        # Later batches add new schemes and records beside the existing ones.
        for filename, expected in [("test_catalogue_batch_a.json", 3), ("test_catalogue_batch_b.json", 4)]:
            batch = load_catalogue(FIXTURES / filename)
            with Session(engine) as session, session.begin():
                for slug in sorted({item["scheme_slug"] for item in batch}):
                    session.add(ScholarshipScheme(name=slug, slug=slug))
            self.assertEqual(run_import(engine, batch, apply=True, output=quiet)["INSERT"], expected)
            self.assertEqual(run_import(engine, batch, output=quiet)["UNCHANGED"], expected)

        body = tracker.ApplicationInput(title='Test application', source_url='https://example.org/award', cycle='2030', notes='Private test note', next_action='Prepare documents')
        app = tracker.create_application(body)
        task = tracker.create_task(app['id'], tracker.TaskInput(title='Request transcript'))
        tracker.create_deadline(app['id'], tracker.DeadlineInput(label='Submit', kind='official', due_date='2030-01-10'))
        tracker.update_task(app['id'], task['id'], tracker.TaskInput(title='Request transcript', completed=True))
        rows = tracker.list_applications()
        self.assertEqual(rows[0]['notes'], 'Private test note')
        self.assertTrue(rows[0]['tasks'][0]['completed'])
        self.assertEqual(str(rows[0]['deadlines'][0]['due_date']), '2030-01-10')
        with self.assertRaises(tracker.HTTPException) as duplicate:
            tracker.create_application(body)
        self.assertEqual(duplicate.exception.status_code, 409)
        tracker.update_application(app['id'], body.model_copy(update={'archived': True, 'status':'submitted'}))
        self.assertEqual(tracker.list_applications(), [])
        self.assertEqual(len(tracker.list_applications(archived=True)), 1)
        tracker.update_application(app['id'], body.model_copy(update={'archived': False}))
        self.assertEqual(len(tracker.list_applications()), 1)
        snapshot = tracker.SourceInput(source_url='https://example.org/award', source_text='Tuition is covered.', evidence={'funding':'Tuition is covered.'}, facts={'funding':'Tuition'}, reviewed=True)
        tracker.update_application(app['id'], body.model_copy(update={'funding':'Tuition', 'source_snapshot':snapshot}))
        saved = tracker.list_applications()[0]
        self.assertEqual(saved['notes'], 'Private test note')
        self.assertEqual(saved['sources'][0]['evidence'], {'funding':'Tuition is covered.'})
        self.assertIsNotNone(saved['sources'][0]['reviewed_at'])
        invalid = snapshot.model_copy(update={'evidence':{'funding':'Made up evidence'}})
        with self.assertRaises(tracker.HTTPException):
            tracker.update_application(app['id'], body.model_copy(update={'notes':'Must roll back', 'source_snapshot':invalid}))
        self.assertEqual(tracker.list_applications()[0]['notes'], 'Private test note')

        self.check_catalogue_deadlines()
        self.check_http_api()
        self.check_thai_eligibility()
        self.check_deadline_calendar()
        self.check_blank_cycle_duplicate()
        self.check_source_pipeline()
        self.check_extraction()
        self.check_database_roles()

    def check_database_roles(self):
        """deploy/roles.sql: the API role only reads the catalogue; the writer imports
        and checks pages; neither reaches the tracker or changes the schema."""
        sql = (Path(__file__).resolve().parent.parent / "deploy" / "roles.sql").read_text(encoding="utf-8")
        passwords = {"catalogue_reader": ("CHANGE_1", "Reader-test-password-7381"),
                     "catalogue_writer": ("CHANGE_2", "Writer-test-password-9264")}
        for placeholder, password in passwords.values():
            sql = sql.replace(f"'{placeholder}'", f"'{password}'")
        with engine.begin() as connection:
            connection.exec_driver_sql(sql, execution_options={"no_parameters": True})
        reader, writer = (create_engine(engine.url.set(username=name, password=password))
                          for name, (_, password) in passwords.items())
        self.addCleanup(reader.dispose)
        self.addCleanup(writer.dispose)
        quiet = lambda _: None

        def denied(role, statement):
            with self.subTest(role=role.url.username, statement=statement):
                with self.assertRaisesRegex(ProgrammingError, "permission denied|must be owner"):
                    with role.begin() as connection:
                        connection.execute(text(statement))

        # Every public route works with the reading role.
        with patch.object(catalogue, "engine", reader):
            client = TestClient(api_app, base_url="http://127.0.0.1:8000")
            for path in ("/api/scholarships?q=quokka", "/api/schemes", "/api/filter-options"):
                self.assertEqual(client.get(path).status_code, 200, path)
            first = client.get("/api/scholarships").json()["items"][0]["id"]
            self.assertEqual(client.get(f"/api/scholarships/{first}").status_code, 200)

        # The writing role loads the catalogue, syncs sources, checks pages and reports.
        loaded = validate_document({"schema_version": 1, "scholarships": [
            {"source_key": "test:role", "scheme_slug": "role-test", "title": "Role award", "cycle": "2030",
             "review_state": "published", "last_checked": "2026-01-01", "official_url": "https://example.org/role"}]})
        schemes = [{"name": "Role [TEST]", "slug": "role-test"}]
        self.assertEqual(run_import(writer, loaded, output=quiet, schemes=schemes)["INSERT"], 1)
        self.assertEqual(run_import(writer, loaded, apply=True, output=quiet, schemes=schemes)["INSERT"], 1)
        updated = [loaded[0] | {"funding_notes": "Updated [TEST]."}]
        self.assertEqual(run_import(writer, updated, apply=True, output=quiet)["UPDATE"], 1)
        self.assertGreater(sync(writer, [], apply=True, output=quiet)["ADD"], 0)

        def page(address):
            return Page(200, address, "text/html", "utf-8", b"<p>" + b"Role check text. " * 20 + b"</p>")

        for day, outcome in ((20, "baseline"), (21, "unchanged")):
            counts = run(writer, page, output=quiet, now=lambda: datetime(2031, 1, day, tzinfo=timezone.utc))
            self.assertGreater(counts["baseline"] + counts["unchanged"] + counts["changed"], 0, outcome)
        with Session(writer) as session:
            build_report(session, date(2031, 1, 22))
        with writer.begin() as connection:
            connection.execute(text("UPDATE scholarships SET source_changed_at = now() WHERE source_key = 'test:role'"))

        for statement in ("SELECT * FROM applications", "SELECT * FROM catalogue_sources",
                          "SELECT * FROM source_snapshots", "UPDATE scholarships SET title = 'x'",
                          "INSERT INTO scholarship_schemes (name, slug) VALUES ('x', 'x')",
                          "DELETE FROM scholarships", "CREATE TABLE intruder (id int)"):
            denied(reader, statement)
        for table in ("applications", "application_deadlines", "application_tasks", "application_sources",
                      "extraction_runs"):
            denied(writer, f"SELECT * FROM {table}")
        for statement in ("DELETE FROM scholarships", "DELETE FROM source_snapshots", "TRUNCATE scholarships",
                          "DROP TABLE scholarships", "CREATE TABLE intruder (id int)"):
            denied(writer, statement)

    def check_extraction(self):
        """Runs, JSONB storage, cache and review on PostgreSQL, with a fake model."""
        quiet = lambda _: None

        class FakeModel:
            extractor, model = "ollama", "fake-model"

            def extract(self, source):
                quote = "Original official text."
                return Reply({"call_status": {"value": "open", "quote": quote},
                              "countries": {"value": ["FI"], "quote": "not on the page\x00"}}, 10, 5)

        def catalogue_rows():
            with engine.connect() as connection:
                return connection.execute(text("SELECT * FROM scholarships ORDER BY id")).all()

        before = catalogue_rows()
        first = run_extraction(engine, FakeModel(), output=quiet)
        self.assertGreater(first.ok, 0)
        self.assertEqual((first.failed, first.proposed, first.quote_rejected), (0, first.ok, first.ok))
        self.assertEqual(run_extraction(engine, FakeModel(), output=quiet).reused, first.ok)
        self.assertEqual(run_extraction(engine, Pattern(), output=quiet).ok, first.ok)
        self.assertEqual(review(engine, output=quiet), first.ok)
        self.assertEqual(catalogue_rows(), before)

        with Session(engine) as session:
            stored = session.scalars(select(ExtractionRun).where(ExtractionRun.extractor == "ollama")
                                     .order_by(ExtractionRun.id)).first()
            self.assertEqual(stored.proposed["call_status"]["value"], "open")
            self.assertEqual(stored.rejected["countries"]["check"], "quote")
            snapshot_id = stored.snapshot_id
        for column, constraint in (("extractor", "ck_extraction_runs_extractor"),
                                   ("status", "ck_extraction_runs_status")):
            with self.assertRaisesRegex(IntegrityError, constraint):
                with engine.begin() as connection:
                    connection.execute(text(f"UPDATE extraction_runs SET {column} = 'other'"))
        # A run goes with its snapshot.
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM source_snapshots WHERE id = :id"), {"id": snapshot_id})
        with Session(engine) as session:
            self.assertEqual(session.scalars(select(ExtractionRun)
                                             .where(ExtractionRun.snapshot_id == snapshot_id)).all(), [])

    def check_source_pipeline(self):
        """Sync, runs, report and importer clearing on PostgreSQL, with fake pages."""
        quiet = lambda _: None
        url = "https://example.org/chev-title"
        extra = "https://example.org/chev-title/funding"
        entries = validate_sources({"schema_version": 1, "sources": [
            {"source_key": "test:chev-title", "url": extra, "kind": "funding"}]})
        preview = sync(engine, entries, output=quiet)
        with Session(engine) as session:
            self.assertEqual(session.scalars(select(CatalogueSource)).all(), [])
        self.assertEqual(sync(engine, entries, apply=True, output=quiet)["ADD"], preview["ADD"])
        self.assertEqual(sync(engine, entries, apply=True, output=quiet)["UNCHANGED"], preview["ADD"])

        pages = {}

        def fake_fetch(address):
            if address == extra:
                raise FetchError("HTTP 404.", status=404, final_url=address)
            body = pages.get(address, "Original official text. " * 20)
            return Page(200, address, "text/html", "utf-8", f"<p>{body}</p>".encode())

        def run_on(day):
            return run(engine, fake_fetch, output=quiet,
                       now=lambda: datetime(2026, 1, day, 3, tzinfo=timezone.utc))

        client = TestClient(api_app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))

        def flagged():
            items = client.get("/api/scholarships", params={"limit": 100}).json()["items"]
            return sorted(i["source_key"] for i in items if i["source_changed_since_check"])

        first = run_on(10)
        self.assertEqual((first["baseline"], first["failed"]), (preview["ADD"] - 1, 1))
        self.assertEqual(flagged(), [])
        pages[url] = "Revised official text. " * 20
        second = run_on(15)
        self.assertEqual((second["changed"], second["failed"]), (1, 1))
        self.assertEqual(flagged(), ["test:chev-title"])

        with Session(engine) as session:
            scholarship = session.scalar(select(Scholarship).where(Scholarship.source_key == "test:chev-title"))
            self.assertEqual(scholarship.source_changed_at, datetime(2026, 1, 15, 3, tzinfo=timezone.utc))
            self.assertEqual(scholarship.review_state, "published")
            scholarship_id = scholarship.id
            report = build_report(session, date(2026, 1, 16))
        detail = client.get(f"/api/scholarships/{scholarship_id}").json()
        self.assertTrue(detail["source_changed_since_check"])
        self.assertIn(("test:chev-title", date(2026, 1, 15)), report["changed"])
        self.assertEqual([(row[1], row[3]) for row in report["failing"]], [("test:chev-title", 2)])

        newer = validate_document({"schema_version": 1, "scholarships": [{
            "source_key": "test:chev-title", "scheme_slug": "chevening-test", "title": "Leadership award",
            "cycle": "2030", "last_checked": "2026-01-20"}]})
        self.assertEqual(run_import(engine, newer, apply=True, output=quiet)["UPDATE"], 1)
        self.assertEqual(flagged(), [])

        # The database itself rejects an unknown kind, and removes history with its record.
        with self.assertRaisesRegex(IntegrityError, "ck_catalogue_sources_kind"):
            with engine.begin() as connection:
                connection.execute(text("UPDATE catalogue_sources SET kind = 'news'"))
        with Session(engine) as session:
            ids = session.scalars(select(CatalogueSource.id)
                                  .where(CatalogueSource.scholarship_id == scholarship_id)).all()
        self.assertEqual(len(ids), 2)
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM scholarships WHERE id = :id"), {"id": scholarship_id})
        with Session(engine) as session:
            self.assertEqual(session.scalars(select(SourceSnapshot).where(SourceSnapshot.source_id.in_(ids))).all(), [])

    def check_thai_eligibility(self):
        """The Thai nationals filter over HTTP, with fictional records in their own scheme."""
        with Session(engine) as session, session.begin():
            session.add(ScholarshipScheme(name="Eligibility [TEST]", slug="thai-test"))

        def record(key, **extra):
            return {
                "source_key": "test:thai-" + key, "scheme_slug": "thai-test", "title": "Eligibility " + key,
                "cycle": "2030", "review_state": "published", "last_checked": "2026-01-01",
                "official_url": f"https://example.org/thai-{key}",
            } | extra

        # Unknown and excluded records come first, so id order cannot pass for eligibility order.
        records = [
            record("unknown", fields_of_study=["ai"], application_deadline="2030-07-01"),
            record("no", open_to_thai=False, fields_of_study=["ai"]),
            record("yes", open_to_thai=True, application_deadline="2030-08-01",
                   eligibility_note="Open to all nationalities [TEST].",
                   english_requirement="IELTS 6.5, no band below 6.0 [TEST]"),
            record("yes-ai", open_to_thai=True, fields_of_study=["ai"], checked_by="assistant"),
            record("draft", open_to_thai=True, review_state="draft", application_deadline="2030-09-01"),
        ]
        run_import(engine, validate_document({"schema_version": 1, "scholarships": records}),
                   apply=True, output=lambda _: None)
        client = TestClient(api_app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))

        def found(**params):
            response = client.get("/api/scholarships", params={"scheme": "thai-test"} | params)
            self.assertEqual(response.status_code, 200, response.text)
            return [(item["source_key"].removeprefix("test:thai-"), item["eligibility_match"])
                    for item in response.json()["items"]]

        unfiltered = [(key, "not_filtered") for key in ("unknown", "no", "yes", "yes-ai")]
        self.assertEqual(found(), unfiltered)
        # "false" is no filter, and the include option does nothing on its own.
        self.assertEqual(found(open_to_thai="false"), unfiltered)
        self.assertEqual(found(include_unstated_eligibility="true"), unfiltered)

        self.assertEqual(found(open_to_thai="true"), [("yes", "confirmed"), ("yes-ai", "confirmed")])
        both = {"open_to_thai": "true", "include_unstated_eligibility": "true"}
        self.assertEqual(found(**both), [("yes", "confirmed"), ("yes-ai", "confirmed"), ("unknown", "unverified")])
        page = client.get("/api/scholarships", params={"scheme": "thai-test", "limit": 1, "offset": 2} | both).json()
        self.assertEqual((page["total"], page["items"][0]["source_key"]), (3, "test:thai-unknown"))

        # AND with other filters; a recorded field still sorts before confirmed eligibility.
        self.assertEqual(found(field="ai", open_to_thai="true"), [("yes-ai", "confirmed")])
        self.assertEqual(found(field="ai", include_unknown_fields="true", **both),
                         [("yes-ai", "confirmed"), ("unknown", "unverified"), ("yes", "confirmed")])
        # Deadline order is not changed by the filter.
        with patch.object(catalogue, "bangkok_today", return_value=TODAY):
            self.assertEqual([key for key, _ in found(sort="deadline", **both)], ["unknown", "yes", "yes-ai"])

        items = client.get("/api/scholarships", params={"scheme": "thai-test"}).json()["items"]
        values = {item["source_key"].removeprefix("test:thai-"): item for item in items}
        self.assertEqual([values[key]["open_to_thai"] for key in ("unknown", "no", "yes")], [None, False, True])
        self.assertEqual((values["yes"]["eligibility_note"], values["yes"]["english_requirement"]),
                         ("Open to all nationalities [TEST].", "IELTS 6.5, no band below 6.0 [TEST]"))
        self.assertEqual((values["unknown"]["eligibility_note"], values["unknown"]["english_requirement"]),
                         (None, None))
        detail = client.get(f"/api/scholarships/{values['yes']['id']}").json()
        self.assertEqual(detail, values["yes"] | {"description": None})
        self.assertEqual((values["yes"]["checked_by"], values["yes-ai"]["checked_by"]), (None, "assistant"))
        self.assertEqual(client.get("/api/scholarships", params={"open_to_thai": "maybe"}).status_code, 422)

    def check_deadline_calendar(self):
        """The .ics route, using the eligibility records above."""
        with Session(engine) as session:
            ids = {row.source_key.removeprefix("test:thai-"): row.id
                   for row in session.scalars(select(Scholarship))
                   if row.source_key and row.source_key.startswith("test:thai-")}
        client = TestClient(api_app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))

        response = client.get(f"/api/scholarships/{ids['yes']}/deadline.ics")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers["content-type"], "text/calendar; charset=utf-8")
        self.assertEqual(response.headers["content-disposition"],
                         'attachment; filename="deadline-test-thai-yes.ics"')
        text_ = response.content.decode("utf-8")
        for line in ("BEGIN:VCALENDAR", "UID:deadline-test:thai-yes@scholarship-tracker",
                     "DTSTART;VALUE=DATE:20300801", "DTEND;VALUE=DATE:20300802",
                     "SUMMARY:Deadline: Eligibility yes", "URL:https://example.org/thai-yes", "END:VCALENDAR"):
            self.assertIn(line + "\r\n", text_)

        def refused(scholarship_id):
            answer = client.get(f"/api/scholarships/{scholarship_id}/deadline.ics")
            return answer.status_code, answer.json()["detail"]

        self.assertEqual(refused(ids["no"]), (404, "No confirmed deadline"))
        # A hidden record with a deadline reads the same as a missing one.
        for scholarship_id in (ids["draft"], 999999):
            self.assertEqual(refused(scholarship_id),
                             (404, "This scholarship is not in the public catalogue"))
        for path in ("abc", "0", "2147483648"):
            self.assertEqual(client.get(f"/api/scholarships/{path}/deadline.ics").status_code, 422, path)

    def check_blank_cycle_duplicate(self):
        body = tracker.ApplicationInput(title='No cycle', source_url='https://example.org/no-cycle')
        self.assertIsNone(body.cycle)
        first = tracker.create_application(body)
        with self.assertRaises(tracker.HTTPException) as refused:
            tracker.create_application(body.model_copy(update={'title': 'Same call again'}))
        self.assertEqual((refused.exception.status_code, refused.exception.detail['existing_id']),
                         (409, first['id']))
        # The duplicate check must not stop the existing application being archived.
        tracker.update_application(first['id'], body.model_copy(update={'archived': True}))
        self.assertIn(first['id'], [row['id'] for row in tracker.list_applications(archived=True)])
        self.assertNotIn(first['id'], [row['id'] for row in tracker.list_applications()])

    def check_head_schema(self):
        head = ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()
        with engine.connect() as connection:
            self.assertEqual(connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one(), head)
        inspector = inspect(engine)
        columns = {column["name"]: column["nullable"] for column in inspector.get_columns("scholarships")}
        for name in ("application_opens", "application_deadline", "deadline_note",
                     "open_to_thai", "eligibility_note", "english_requirement", "checked_by"):
            self.assertTrue(columns[name])
        # The migration adds no default, so existing and new rows start as unknown.
        with engine.connect() as connection:
            self.assertEqual(connection.execute(text(
                "SELECT count(*) FROM scholarships WHERE open_to_thai IS NOT NULL "
                "OR eligibility_note IS NOT NULL OR english_requirement IS NOT NULL")).scalar_one(), 0)
        self.assertIn("ix_scholarships_application_deadline",
                      {index["name"] for index in inspector.get_indexes("scholarships")})
        self.assertTrue(columns["source_changed_at"])
        self.assertIn("ix_extraction_runs_snapshot_extractor",
                      {index["name"] for index in inspector.get_indexes("extraction_runs")})
        self.assertIn("ix_source_snapshots_source_fetched",
                      {index["name"] for index in inspector.get_indexes("source_snapshots")})
        self.assertIn("uq_catalogue_sources_scholarship_url",
                      {item["name"] for item in inspector.get_unique_constraints("catalogue_sources")})
        with self.assertRaisesRegex(IntegrityError, "ck_scholarships_checked_by"):
            with engine.begin() as connection:
                connection.execute(text("UPDATE scholarships SET checked_by = 'someone'"))
        # The database itself refuses a reversed pair, even without the importer.
        with self.assertRaisesRegex(IntegrityError, "ck_scholarships_application_dates"):
            with engine.begin() as connection:
                connection.execute(text(
                    "UPDATE scholarships SET application_opens = '2030-02-02', application_deadline = '2030-02-01'"))

    def check_catalogue_search(self):
        """Search behaviour restored from main, run against the five fixture records."""
        drafts = validate_document({"schema_version": 1, "scholarships": [
            {"source_key": "test:" + state, "scheme_slug": "test-us", "title": "Test " + state,
             "cycle": None, "review_state": state, "fields_of_study": ["ai"]}
            for state in ("draft", "needs_review", "archived")
        ]})
        run_import(engine, drafts, apply=True, output=lambda _: None)
        self.assertEqual(search()["total"], 5)
        self.assertEqual(search(country="FI", degree="master", funding="full")["total"], 1)
        self.assertEqual(search(country="US", degree="master", funding="full")["total"], 0)
        self.assertEqual(search(field="ai")["total"], 2)
        possible = search(field="ai", include_unknown_fields=True)
        self.assertEqual(possible["total"], 5)
        self.assertEqual([item["field_match"] for item in possible["items"]],
                         ["exact", "exact", "unverified", "unverified", "unverified"])
        possible_gb = search(country="GB", degree="master", field="ai", include_unknown_fields=True)
        self.assertEqual(possible_gb["total"], 1)
        self.assertEqual(possible_gb["items"][0]["field_match"], "unverified")
        self.assertEqual(search(country="GB", degree="master", field="ai")["total"], 0)
        self.assertEqual(search(field="ai", limit=1, offset=1)["total"], 2)
        self.assertEqual(len(search(field="ai", limit=1, offset=1)["items"]), 1)
        self.assertIn("ai", catalogue.filter_options()["fields"])
        self.assertIn("test-us", {scheme["slug"] for scheme in catalogue.list_schemes()})

    def check_catalogue_deadlines(self):
        """Fictional records in their own scheme, only ever in the disposable database."""
        with Session(engine) as session, session.begin():
            session.add(ScholarshipScheme(name="Deadline test", slug="deadline-test"))
        # Deliberately not in date order, so id order cannot pass for deadline order.
        deadlines = [
            ("unknown", None), ("past-old", "2030-05-01"), ("in-31", "2030-07-16"),
            ("in-30-first", "2030-07-15"), ("today", "2030-06-15"), ("far", "2031-07-01"),
            ("past-recent", "2030-06-14"), ("in-30-second", "2030-07-15"),
        ]
        records = []
        for name, deadline in deadlines:
            records.append({
                "source_key": "test:" + name, "scheme_slug": "deadline-test", "title": name,
                "cycle": "2030", "review_state": "published", "last_checked": "2026-01-01",
                "official_url": f"https://example.org/{name}", "application_deadline": deadline,
            })
        records[4] |= {"application_opens": "2030-01-10", "deadline_note": "23:59 Bangkok time", "countries": ["FI"]}
        records.append(records[4] | {"source_key": "test:hidden-draft", "title": "hidden-draft", "review_state": "draft"})
        clean = validate_document({"schema_version": 1, "scholarships": records})
        self.assertEqual(run_import(engine, clean, apply=True, output=lambda _: None)["INSERT"], 9)
        self.assertEqual(run_import(engine, clean, output=lambda _: None)["UNCHANGED"], 9)

        def titles(**changes):
            return [item["title"] for item in search(scheme="deadline-test", **changes)["items"]]

        with patch.object(catalogue, "bangkok_today", return_value=TODAY):
            item = next(i for i in search(scheme="deadline-test")["items"] if i["title"] == "today")
            self.assertEqual(
                (item["source_key"], item["application_opens"], item["application_deadline"], item["deadline_note"]),
                ("test:today", date(2030, 1, 10), TODAY, "23:59 Bangkok time"))
            self.assertEqual(titles(), [name for name, _ in deadlines])

            self.assertEqual(titles(closing_within_days=1), ["today"])
            self.assertEqual(set(titles(closing_within_days=30)), {"today", "in-30-first", "in-30-second"})
            self.assertEqual(set(titles(closing_within_days=365)),
                             {"today", "in-30-first", "in-30-second", "in-31"})
            self.assertEqual(titles(closing_within_days=30, country="FI"), ["today"])
            self.assertEqual(set(titles(hide_past_deadlines=True)),
                             {"unknown", "in-31", "in-30-first", "today", "far", "in-30-second"})

            upcoming = ["today", "in-30-first", "in-30-second", "in-31", "far"]
            by_deadline = upcoming + ["past-recent", "past-old", "unknown"]
            self.assertEqual(titles(sort="deadline"), by_deadline)
            self.assertEqual(titles(sort="deadline", hide_past_deadlines=True), upcoming + ["unknown"])
            self.assertEqual(titles(sort="deadline", limit=3, offset=3), by_deadline[3:6])
            self.assertEqual(search(scheme="deadline-test", sort="deadline", limit=3)["total"], 8)

            # Across the whole catalogue, every unknown deadline sorts after every known one.
            everything = [i["application_deadline"] for i in search(sort="deadline", limit=100)["items"]]
            known = sum(value is not None for value in everything)
            self.assertEqual(known, 7)
            self.assertTrue(all(value is None for value in everything[known:]))

        # A day later the former "today" counts as past.
        with patch.object(catalogue, "bangkok_today", return_value=TODAY + timedelta(days=1)):
            self.assertNotIn("today", titles(hide_past_deadlines=True))

        bangkok = timezone(timedelta(hours=7))
        before = datetime.now(bangkok).date()
        actual = catalogue.bangkok_today()
        self.assertIn(actual, {before, datetime.now(bangkok).date()})

    def check_http_api(self):
        """The real routes over HTTP: keyword search, detail, bad parameters, tracker."""
        with Session(engine) as session, session.begin():
            session.add(ScholarshipScheme(name="Chevening [TEST]", slug="chevening-test"))
            session.add(ScholarshipScheme(name="Plain [TEST]", slug="plain-test"))

        def record(key, scheme, title, **extra):
            return {
                "source_key": "test:" + key, "scheme_slug": scheme, "title": title,
                "cycle": "2030", "review_state": "published", "last_checked": "2026-01-01",
                "official_url": f"https://example.org/{key}",
            } | extra

        # Order matters: ids follow it, and the tie-break checks rely on that.
        records = [
            record("chev-title", "chevening-test", "Leadership award"),
            record("chev-notes", "chevening-test", "Second award",
                   funding_notes="Covers leadership training."),
            record("chev-other", "chevening-test", "Science award",
                   description="Marine research."),
            record("q-desc", "plain-test", "General grant", description="Mentions quokka once.",
                   application_deadline="2030-07-01", countries=["FI"]),
            record("q-title", "plain-test", "Quokka grant", application_deadline="2030-08-01"),
            record("q-desc-ai", "plain-test", "Other grant", description="Mentions quokka once.",
                   fields_of_study=["ai"]),
            *[record("q-" + state, "plain-test", "Quokka hidden " + state, review_state=state)
              for state in ("draft", "needs_review", "archived")],
        ]
        clean = validate_document({"schema_version": 1, "scholarships": records})
        run_import(engine, clean, apply=True, output=lambda _: None)
        with Session(engine) as session:
            ids = {row.source_key.removeprefix("test:"): row.id
                   for row in session.scalars(select(Scholarship)) if row.source_key}
        names = {value: key for key, value in ids.items()}

        # The tracker only answers local callers, so the client presents itself as one.
        client = TestClient(api_app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))

        def found(**params):
            response = client.get("/api/scholarships", params={"limit": 100} | params)
            self.assertEqual(response.status_code, 200, response.text)
            body = response.json()
            self.assertEqual(body["total"], len(body["items"]))
            return [names[item["id"]] for item in body["items"]]

        # Words split across the two tables: scheme name plus title or funding notes.
        self.assertEqual(set(found(q="chevening leadership", scheme="chevening-test")),
                         {"chev-title", "chev-notes"})
        self.assertEqual(found(q="chevening marine"), ["chev-other"])
        # -word excludes, whether the word is in the scholarship or the scheme name.
        self.assertEqual(found(q="chevening -leadership", scheme="chevening-test"), ["chev-other"])
        self.assertEqual(found(q="award -chevening", scheme="chevening-test"), [])
        without = found(q="-chevening")
        self.assertIn("q-title", without)
        self.assertFalse({"chev-title", "chev-notes", "chev-other"} & set(without))
        self.assertEqual(found(q='"leadership training"'), ["chev-notes"])
        self.assertEqual(found(q='"training leadership"'), [])

        # Ranking: a title match beats description matches; equal ranks fall back to id.
        self.assertEqual(found(q="quokka"), ["q-title", "q-desc", "q-desc-ai"])
        self.assertEqual(found(q="  quokkas  "), ["q-title", "q-desc", "q-desc-ai"])
        # Text rank comes first, then the exact field match, then id.
        self.assertEqual(found(q="quokka", field="ai", include_unknown_fields=True),
                         ["q-title", "q-desc-ai", "q-desc"])
        self.assertEqual(found(q="quokka", field="ai"), ["q-desc-ai"])
        self.assertEqual(found(q="quokka", country="FI"), ["q-desc"])
        self.assertEqual(found(q="quokka", scheme="chevening-test"), [])
        with patch.object(catalogue, "bangkok_today", return_value=TODAY):
            self.assertEqual(found(q="quokka", sort="deadline"),
                             ["q-desc", "q-title", "q-desc-ai"])
        page = client.get("/api/scholarships", params={"q": "quokka", "limit": 1, "offset": 1}).json()
        self.assertEqual((page["total"], [names[i["id"]] for i in page["items"]]), (3, ["q-desc"]))
        self.assertNotIn("description", page["items"][0])

        detail = client.get(f"/api/scholarships/{ids['q-desc']}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(set(detail.json()), set(page["items"][0]) | {"description"})
        self.assertEqual(detail.json()["description"], "Mentions quokka once.")
        self.assertEqual(detail.json(), page["items"][0] | {"description": "Mentions quokka once."})

        hidden = [ids["q-draft"], ids["q-needs_review"], ids["q-archived"], 999999]
        for scholarship_id in hidden:
            response = client.get(f"/api/scholarships/{scholarship_id}")
            self.assertEqual((response.status_code, response.json()),
                             (404, {"detail": "This scholarship is not in the public catalogue"}))

        for query in ({"q": ""}, {"q": "   "}, {"q": "a" * 201}, {"q": "a\x00b"},
                      {"degree": "diploma"}, {"country": "GBR"}, {"sort": "title"},
                      {"limit": 0}, {"offset": -1}, {"closing_within_days": 366}, {"field": "  "}):
            self.assertEqual(client.get("/api/scholarships", params=query).status_code, 422, query)
        # The length limit applies after trimming.
        self.assertEqual(found(q=" " + "a" * 200 + " "), [])
        for path in ("abc", "0", "2147483648"):
            self.assertEqual(client.get(f"/api/scholarships/{path}").status_code, 422, path)

        applications = client.get("/api/applications")
        self.assertEqual(applications.status_code, 200)
        self.assertEqual([row["title"] for row in applications.json()], ["Test application"])
        # A caller that is not local is still refused.
        self.assertEqual(TestClient(api_app).get("/api/applications").status_code, 403)

    @classmethod
    def tearDownClass(cls):
        engine.dispose()


if __name__ == "__main__":
    unittest.main()
