"""Show each record's current values beside every extractor's proposals. Reads only.

Run from backend:
  python -m extraction.review [--source-id N] [--extractor pattern|gemini|ollama]

To use a value: check the official page, edit the data file, then preview and
apply it with import_catalogue_json.py. Nothing is applied from here.
"""
import argparse
import json
import sys

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from extraction import EXTRACTORS, FIELDS
from extraction.run import RunError, active_sources, latest_snapshot
from local_time import bangkok_date
from models import CatalogueSource, ExtractionRun, Scholarship, SourceSnapshot
from pipeline.run import positive


def clean(value):
    """One printable line: page and model text must not control the terminal."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())


def current_value(record, name):
    value = getattr(record, name)
    if value is None or (name in ("funding_category", "call_status") and value == "unknown"):
        return "unknown"
    return value.isoformat() if hasattr(value, "isoformat") else clean(value)


def latest_runs(session, source_id, content_hash, extractors):
    """For each extractor, its newest successful run on this page content, else its newest failure."""
    chosen = {}
    for extractor in extractors:
        runs = session.scalars(
            select(ExtractionRun)
            .join(SourceSnapshot, ExtractionRun.snapshot_id == SourceSnapshot.id)
            .where(SourceSnapshot.source_id == source_id, SourceSnapshot.content_hash == content_hash,
                   ExtractionRun.extractor == extractor)
            .order_by(ExtractionRun.id.desc())
        ).all()
        if runs:
            chosen[extractor] = next((item for item in runs if item.status == "ok"), runs[0])
    return chosen


def format_field(run, name):
    if run.status != "ok":
        return ["run failed"]
    if name in run.proposed:
        item = run.proposed[name]
        return [f"{clean(item['value'])}  [quote verified]", f"\"{clean(item['quote'])}\""]
    if name in run.rejected:
        item = run.rejected[name]
        state = {"quote": "quote NOT verified", "support": "quote found, value not stated in it"}.get(
            item["check"], "quote verified, value invalid")
        lines = [f"REJECTED {clean(item['value'])}  [{state}] {clean(item['reason'])}"]
        if item.get("quote"):
            lines.append(f"\"{clean(item['quote'])}\"")
        return lines
    return ["(no proposal)"]


def review(engine, source_id=None, extractor=None, output=print):
    extractors = (extractor,) if extractor else EXTRACTORS
    shown = 0
    with Session(engine) as session:
        sources = active_sources(session, source_id)
        if source_id is not None and not sources:
            raise RunError(f"No active source with id {source_id}")
        for source in sources:
            snapshot = latest_snapshot(session, source.id)
            if snapshot is None:
                continue
            runs = latest_runs(session, source.id, snapshot.content_hash, extractors)
            if not runs:
                continue
            shown += 1
            record = session.scalar(
                select(Scholarship)
                .join(CatalogueSource, CatalogueSource.scholarship_id == Scholarship.id)
                .where(CatalogueSource.id == source.id))
            output(f"\n=== {clean(source.source_key)}  (source {source.id}, snapshot of "
                   f"{bangkok_date(snapshot.fetched_at)})")
            output(f"{clean(record.title)} | cycle: {clean(record.cycle or 'unknown')} | "
                   f"last checked: {record.last_checked or 'never'}")
            output(clean(source.url))
            for name, item in runs.items():
                cut = ", page cut" if item.input_truncated else ""
                note = f"FAILED: {clean(item.error)}" if item.status != "ok" else f"{item.duration_ms} ms"
                output(f"  {name}: run {item.id}, {clean(item.model)}, {item.prompt_version}, "
                       f"input {item.input_chars} chars{cut}, {note}")
            for field_name in FIELDS:
                output(f"\n{field_name}")
                output(f"  catalogue: {current_value(record, field_name)}")
                for name, item in runs.items():
                    first, *rest = format_field(item, field_name)
                    output(f"  {name + ':':<11}{first}")
                    for line in rest:
                        output(f"             {line}")
            ignored = [f"{name}: {clean(key)}" for name, item in runs.items()
                       for key, entry in item.rejected.items() if entry["check"] == "field"]
            if ignored:
                output("\nignored extra fields: " + ", ".join(ignored))
    if not shown:
        output("No extraction runs for the latest snapshots. Run: python -m extraction.run --extractor pattern")
    return shown


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m extraction.review", description=__doc__)
    parser.add_argument("--source-id", type=positive)
    parser.add_argument("--extractor", choices=EXTRACTORS)
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(errors="replace")
    try:
        from database import engine
        review(engine, source_id=args.source_id, extractor=args.extractor)
    except RunError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("ERROR: Database operation failed. Check Docker/PostgreSQL and run: python -m alembic upgrade head",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
