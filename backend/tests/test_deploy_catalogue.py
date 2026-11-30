"""Offline tests for loading the public catalogue, with fictional records in SQLite.

Run from backend: python -m unittest discover -s tests -p "test_deploy*.py" -v
"""
import json
from pathlib import Path
import tempfile
import unittest

from sqlalchemy import JSON, create_engine, select
from sqlalchemy.orm import Session

from deploy.load_catalogue import load, read_records
from import_catalogue_json import CatalogueError
from models import Base, Scholarship, ScholarshipScheme
from pipeline.sources import DEFAULT_FILE, load_file, sync

SCHEMES = [{"name": "Test scheme", "slug": "test"}, {"name": "Unused scheme", "slug": "unused"}]


def record(key, state="published", **extra):
    return {"source_key": "test:" + key, "scheme_slug": "test", "title": key, "cycle": "2030",
            "review_state": state, "official_url": f"https://www.example.org/{key}",
            "last_checked": "2026-01-01"} | extra


class LoadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name in ["countries", "degree_levels", "fields_of_study"]:
            column = Scholarship.__table__.c[name]
            column.type = column.type.with_variant(JSON(none_as_null=True), "sqlite")

    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.addCleanup(self.engine.dispose)
        self.path = Path(self.directory.name)
        self.write("a.json", [record("shown"), record("hidden-draft", "draft")])
        self.write("b.json", [record("manual-draft", "draft"), record("other")])
        self.write_sources([{"source_key": "test:manual-draft", "url": "https://www.example.org/manual-draft",
                             "reason": "Refused [TEST]."}])
        self.output = []

    def write(self, name, records):
        (self.path / name).write_text(json.dumps({"schema_version": 1, "scholarships": records}), encoding="utf-8")

    def write_sources(self, manual):
        (self.path / "sources.json").write_text(
            json.dumps({"schema_version": 1, "sources": [], "manual_only": manual}), encoding="utf-8")

    def load(self, apply=False):
        return load(self.engine, SCHEMES, self.path, apply=apply, output=self.output.append)

    def states(self):
        with Session(self.engine) as session:
            return {row.source_key.removeprefix("test:"): row.review_state
                    for row in session.scalars(select(Scholarship))}

    def schemes(self):
        with Session(self.engine) as session:
            return sorted(session.scalars(select(ScholarshipScheme.slug)))

    def test_preview_saves_nothing_then_apply_loads_once(self):
        self.assertEqual(self.load()["INSERT"], 3)
        self.assertEqual((self.states(), self.schemes()), ({}, []))
        self.assertIn("NEW SCHEME: test", self.output)
        self.assertIn("LEFT LOCAL: test:hidden-draft (draft)", self.output)
        self.assertEqual(self.load(apply=True)["INSERT"], 3)
        # Only published records, and the draft the manual-only list needs.
        self.assertEqual(self.states(), {"shown": "published", "other": "published", "manual-draft": "draft"})
        self.assertEqual(self.schemes(), ["test", "unused"])
        self.assertEqual(self.load(apply=True)["UNCHANGED"], 3)
        # The source list can then be built: every key it names is there.
        extras, manual = load_file(self.path / "sources.json")
        self.assertEqual(sync(self.engine, extras, apply=True, output=self.output.append, manual=manual)["ADD"], 2)

    def test_unpublishing_reaches_a_record_that_is_already_there(self):
        self.load(apply=True)
        self.write("a.json", [record("shown", "needs_review"), record("hidden-draft", "draft")])
        self.assertEqual(self.load(apply=True)["UPDATE"], 1)
        self.assertEqual(self.states()["shown"], "needs_review")
        self.assertNotIn("hidden-draft", self.states())

    def test_a_bad_batch_saves_nothing_not_even_schemes(self):
        self.write("c.json", [record("unknown-scheme", scheme_slug="missing")])
        with self.assertRaisesRegex(CatalogueError, "Unknown schemes"):
            self.load(apply=True)
        self.assertEqual((self.states(), self.schemes()), ({}, []))

    def test_a_record_in_two_files_is_refused(self):
        self.write("c.json", [record("shown")])
        with self.assertRaisesRegex(CatalogueError, "repeats"):
            read_records(self.path)

    def test_shipped_files_load_together(self):
        # Format only: which records are published changes as they are reviewed.
        self.assertGreater(len(read_records(DEFAULT_FILE.parent)), 0)


if __name__ == "__main__":
    unittest.main()
