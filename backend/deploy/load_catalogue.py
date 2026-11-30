"""Load or update the public catalogue in a database, from the files in data/.

  python -m deploy.load_catalogue            preview; saves nothing
  python -m deploy.load_catalogue --apply    save

It takes the published records, the records data/sources.json refers to, and
those the database already has (so that unpublishing reaches it too). Other drafts
stay local. Everything comes from the repository files: no tracker data and no
snapshots from this computer. Afterwards run: python -m pipeline.sources sync
"""
import argparse
import sys

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from import_catalogue_json import CatalogueError, load_catalogue, run_import
from models import Scholarship
from pipeline.sources import DEFAULT_FILE, SourcesError, load_file


def read_records(directory=DEFAULT_FILE.parent):
    """Every record of every data file, each validated, with no repeats between files."""
    records, keys, identities = [], set(), set()
    for path in sorted(directory.glob("*.json")):
        if path.name == DEFAULT_FILE.name:
            continue
        for record in load_catalogue(path):
            identity = (record["scheme_slug"], record["title"], record["cycle"])
            if record["source_key"] in keys or identity in identities:
                raise CatalogueError(f"{path.name}: {record['source_key']} repeats a record of another file")
            keys.add(record["source_key"])
            identities.add(identity)
            records.append(record)
    return records


def public_records(records, referenced, existing):
    wanted = set(referenced) | set(existing)
    return [record for record in records
            if record.get("review_state") == "published" or record["source_key"] in wanted]


def load(engine, schemes, directory=DEFAULT_FILE.parent, apply=False, output=print):
    records = read_records(directory)
    extras, manual = load_file(directory / DEFAULT_FILE.name)
    with Session(engine) as session:
        existing = set(session.scalars(select(Scholarship.source_key)))
    selected = public_records(records, {entry["source_key"] for entry in [*extras, *manual]}, existing)
    chosen = {record["source_key"] for record in selected}
    for record in records:
        if record["source_key"] not in chosen:
            output(f"LEFT LOCAL: {record['source_key']} ({record.get('review_state', 'draft')})")
    return run_import(engine, selected, apply=apply, output=output, schemes=schemes)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m deploy.load_catalogue", description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Save the planned changes")
    args = parser.parse_args(argv)
    try:
        from database import engine
        from seed import SCHEMES
        load(engine, SCHEMES, apply=args.apply)
    except (CatalogueError, SourcesError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("ERROR: Database operation failed. Check the connection string, the role and the migrations.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
