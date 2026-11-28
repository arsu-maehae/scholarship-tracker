"""Integration checks against an explicitly configured, empty disposable PostgreSQL database.

Run separately from the SQLite unit suite. The test never drops or clears tables.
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
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

if os.environ.get("POSTGRES_DB") != "scholarship_tracker_test":
    raise RuntimeError("Set POSTGRES_DB=scholarship_tracker_test for a disposable test database")

from database import engine
from import_catalogue_json import load_catalogue, run_import, validate_document
from models import Scholarship, ScholarshipScheme
import catalogue
import tracker
from main import app as api_app

# Fixed "today" for deadline checks, so the results never depend on the clock.
TODAY = date(2030, 6, 15)

SEARCH_DEFAULTS = dict(
    q=None, country=None, degree=None, field=None, include_unknown_fields=False, funding=None,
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
        cls.records = load_catalogue(Path("data/scholarships.json"))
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

        for filename, expected in [("data/reviewed_2026-11-18.json", 3), ("data/reviewed_global_2026-11-18.json", 4)]:
            batch = load_catalogue(Path(filename))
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
        self.check_blank_cycle_duplicate()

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
        for name in ("application_opens", "application_deadline", "deadline_note"):
            self.assertTrue(columns[name])
        self.assertIn("ix_scholarships_application_deadline",
                      {index["name"] for index in inspector.get_indexes("scholarships")})
        # The database itself refuses a reversed pair, even without the importer.
        with self.assertRaisesRegex(IntegrityError, "ck_scholarships_application_dates"):
            with engine.begin() as connection:
                connection.execute(text(
                    "UPDATE scholarships SET application_opens = '2030-02-02', application_deadline = '2030-02-01'"))

    def check_catalogue_search(self):
        """Search behaviour restored from main, run against the five starter records."""
        drafts = validate_document({"schema_version": 1, "scholarships": [
            {"source_key": "test:" + state, "scheme_slug": "fulbright", "title": "Test " + state,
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
        self.assertIn("fulbright", {scheme["slug"] for scheme in catalogue.list_schemes()})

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
