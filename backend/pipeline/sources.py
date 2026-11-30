"""Keep catalogue_sources in step with the catalogue and data/sources.json.

Run from backend:
  python -m pipeline.sources sync            preview; writes nothing
  python -m pipeline.sources sync --apply    save

Each record that is not archived gets a primary source from its official_url.
The file adds reviewed extra pages, and lists under manual_only the pages that
must be checked by hand. Sources that are no longer wanted, manual ones included,
become inactive; they and their snapshots are never deleted.
"""
import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys

from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from import_catalogue_json import KEY_PATTERN, CatalogueError, no_duplicate_keys
from models import CatalogueSource, Scholarship
from pipeline.official_page import FetchError, normalize_public_https_url

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "data" / "sources.json"
EXTRA_KINDS = ("funding", "faq", "other")
ACTIONS = ("ADD", "REACTIVATE", "UPDATE", "DEACTIVATE", "UNCHANGED")


class SourcesError(ValueError):
    """A problem the owner can fix in the sources file."""


def check_entries(document, name, third, third_problem):
    """One list of the file, as {source_key, url, third} with normalised URLs."""
    if (not isinstance(document, dict)
            or not {"schema_version", "sources"} <= set(document) <= {"schema_version", "sources", "manual_only"}):
        raise SourcesError("Expected an object containing schema_version, sources and optionally manual_only")
    if type(document["schema_version"]) is not int or document["schema_version"] != 1:
        raise SourcesError("schema_version must be the integer 1")
    entries = document.get(name, [])
    if not isinstance(entries, list) or len(entries) > 2000:
        raise SourcesError(f"{name} must be an array of at most 2000 entries")
    clean, seen = [], set()
    for index, entry in enumerate(entries, 1):
        def fail(message):
            raise SourcesError(f"{name} entry {index}: {message}")
        if not isinstance(entry, dict) or set(entry) != {"source_key", "url", third}:
            fail(f"must be an object with exactly source_key, url and {third}")
        key = entry["source_key"]
        if not isinstance(key, str) or not KEY_PATTERN.fullmatch(key):
            fail("source_key is not a valid catalogue key")
        problem = third_problem(entry[third])
        if problem:
            fail(problem)
        try:
            url = normalize_public_https_url(entry["url"])
        except FetchError as error:
            fail(str(error))
        if (key, url) in seen:
            fail(f"duplicate url for {key}")
        seen.add((key, url))
        clean.append({"source_key": key, "url": url, third: entry[third]})
    return clean


def kind_problem(kind):
    if kind not in EXTRA_KINDS:
        return f"kind must be one of {', '.join(EXTRA_KINDS)}; primary comes from official_url"


def reason_problem(reason):
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 200 or not reason.isprintable():
        return "reason must be one line of 1 to 200 characters"


def validate_sources(document):
    """Check the whole file; return the extra pages."""
    validate_manual(document)
    return check_entries(document, "sources", "kind", kind_problem)


def validate_manual(document):
    """The pages to check by hand."""
    return check_entries(document, "manual_only", "reason", reason_problem)


def read_document(path):
    path = Path(path)
    if path.stat().st_size > 5 * 1024 * 1024:
        raise SourcesError("The sources file exceeds the 5 MiB input limit")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=no_duplicate_keys)
    except (json.JSONDecodeError, UnicodeError, RecursionError, CatalogueError) as error:
        raise SourcesError(f"Invalid sources file: {error}") from None


def load_file(path):
    """(extra pages, manual-only pages) from one validated file."""
    document = read_document(path)
    return validate_sources(document), validate_manual(document)


@dataclass
class Change:
    action: str
    label: str
    scholarship_id: int
    url: str
    kind: str
    row: CatalogueSource | None


def label_for(scholarship):
    return scholarship.source_key or f"scholarship {scholarship.id}"


def make_plan(session, extras, manual, output):
    scholarships = session.scalars(select(Scholarship).order_by(Scholarship.id)).all()
    by_id = {item.id: item for item in scholarships}
    by_key = {item.source_key: item for item in scholarships if item.source_key}
    unknown = sorted({entry["source_key"] for entry in [*extras, *manual]} - by_key.keys())
    if unknown:
        raise SourcesError("Unknown source_key: " + ", ".join(unknown))

    wanted = {}  # (scholarship_id, url) -> kind
    for item in scholarships:
        if item.review_state == "archived" or not item.official_url:
            continue
        try:
            wanted[item.id, normalize_public_https_url(item.official_url)] = "primary"
        except FetchError as error:
            output(f"SKIP: {label_for(item)}: official_url cannot be fetched. {error}")
    for entry in extras:
        item = by_key[entry["source_key"]]
        if item.review_state == "archived":
            output(f"SKIP: {entry['source_key']} is archived: {entry['url']}")
            continue
        if (item.id, entry["url"]) in wanted:
            raise SourcesError(f"{entry['source_key']}: {entry['url']} is already its primary source")
        wanted[item.id, entry["url"]] = entry["kind"]
    # A manual page is not wanted, so an active source for it is retired below.
    for entry in manual:
        item = by_key[entry["source_key"]]
        if item.review_state == "archived":
            continue
        if wanted.pop((item.id, entry["url"]), None) is None:
            raise SourcesError(f"{entry['source_key']}: {entry['url']} is manual_only but is not one of its sources")
        output(f"MANUAL ONLY: {entry['source_key']} {entry['url']} ({entry['reason']})")

    existing ={(row.scholarship_id, row.url): row
                for row in session.scalars(select(CatalogueSource).order_by(CatalogueSource.id))}
    plan = []
    for (scholarship_id, url), kind in wanted.items():
        row = existing.get((scholarship_id, url))
        action = ("ADD" if row is None else "REACTIVATE" if not row.active
                  else "UPDATE" if row.kind != kind else "UNCHANGED")
        plan.append(Change(action, label_for(by_id[scholarship_id]), scholarship_id, url, kind, row))
    for (scholarship_id, url), row in existing.items():
        if row.active and (scholarship_id, url) not in wanted:
            plan.append(Change("DEACTIVATE", label_for(by_id[scholarship_id]), scholarship_id, url, row.kind, row))
    return plan


def sync(engine, extras, apply=False, output=print, manual=()):
    counts = dict.fromkeys(ACTIONS, 0)
    with Session(engine) as session, session.begin():
        if apply and engine.dialect.name == "postgresql":
            session.execute(text("SELECT pg_advisory_xact_lock(724139803)"))
        for change in make_plan(session, extras, manual, output):
            counts[change.action] += 1
            if change.action != "UNCHANGED":
                output(f"{change.action}: {change.label} [{change.kind}] {change.url}")
            if not apply:
                continue
            if change.action == "ADD":
                session.add(CatalogueSource(scholarship_id=change.scholarship_id, url=change.url, kind=change.kind))
            elif change.action == "DEACTIVATE":
                change.row.active = False
            elif change.action in ("REACTIVATE", "UPDATE"):
                change.row.active, change.row.kind = True, change.kind
    output(("SAVED" if apply else "PREVIEW ONLY; nothing saved") + ": "
           + ", ".join(f"{count} {action.lower()}" for action, count in counts.items()))
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pipeline.sources", description=__doc__)
    command = parser.add_subparsers(dest="command", required=True).add_parser(
        "sync", help="Create and retire sources from the catalogue and the sources file")
    command.add_argument("--file", type=Path, default=DEFAULT_FILE,
                         help="Extra and manual-only sources (default: data/sources.json)")
    command.add_argument("--apply", action="store_true", help="Save the planned changes")
    args = parser.parse_args(argv)
    try:
        extras, manual = load_file(args.file)
        from database import engine
        sync(engine, extras, apply=args.apply, manual=manual)
    except (SourcesError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("ERROR: Database operation failed. Check Docker/PostgreSQL and run: python -m alembic upgrade head",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
