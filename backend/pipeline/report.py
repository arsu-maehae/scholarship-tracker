"""Print a data-quality report. It reads only, and findings never fail the command.

Run from backend: python -m pipeline.report
"""
import argparse
import sys

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from local_time import bangkok_date
from models import CatalogueSource, Scholarship, SourceSnapshot
from pipeline.run import summary_line
from pipeline.sources import DEFAULT_FILE, SourcesError, load_file

STALE_DAYS = 90
DEAD_AFTER = 3  # failures in a row before a source is called dead


def name_of(scholarship):
    return scholarship.source_key or f"scholarship {scholarship.id}"


def build_report(session, today, manual=()):
    """manual: the manual_only entries of the sources file."""
    records = session.scalars(
        select(Scholarship).where(Scholarship.review_state != "archived").order_by(Scholarship.id)
    ).all()
    sources = session.execute(
        select(CatalogueSource, Scholarship)
        .join(Scholarship, CatalogueSource.scholarship_id == Scholarship.id)
        .where(CatalogueSource.active, Scholarship.review_state != "archived")
        .order_by(CatalogueSource.id)
    ).all()
    failing, never_fetched = [], 0
    for source, scholarship in sources:
        attempts = session.execute(
            select(SourceSnapshot.content_hash, SourceSnapshot.error)
            .where(SourceSnapshot.source_id == source.id)
            .order_by(SourceSnapshot.fetched_at.desc(), SourceSnapshot.id.desc())
        ).all()
        if not attempts:
            never_fetched += 1
            continue
        failures = 0
        for attempt in attempts:  # newest first
            if attempt.content_hash is not None:
                break
            failures += 1
        if failures:
            failing.append((source.id, name_of(scholarship), source.url, failures, summary_line(attempts[0].error)))
    by_key = {item.source_key: item for item in records if item.source_key}
    active = {(source.scholarship_id, source.url) for source, _ in sources}
    by_hand = [(entry["source_key"], entry["url"], entry["reason"], item.last_checked,
                (item.id, entry["url"]) in active)
               for entry in manual if (item := by_key.get(entry["source_key"])) is not None]
    return {
        "active_sources": len(sources),
        "never_fetched": never_fetched,
        "failing": failing,
        "manual": by_hand,
        "changed": [(name_of(item), bangkok_date(item.source_changed_at))
                    for item in records if item.source_changed_at is not None],
        "unchecked": [(name_of(item), item.last_checked) for item in records
                      if item.last_checked is None or (today - item.last_checked).days >= STALE_DAYS],
        "no_deadline": [name_of(item) for item in records
                        if item.review_state == "published" and item.application_deadline is None],
    }


def format_report(report, today):
    lines = [f"Data quality report, {today} (Asia/Bangkok)",
             f"Active sources: {report['active_sources']}; never fetched: {report['never_fetched']}", ""]

    def section(title, rows):
        lines.append(f"{title}: {len(rows)}")
        lines.extend(f"  {row}" for row in rows)
        lines.append("")

    section("Failing sources", [
        f"source {source_id} {name}: {count} in a row{' (DEAD)' if count >= DEAD_AFTER else ''}. {error}\n    {url}"
        for source_id, name, url, count, error in report["failing"]])
    section("Manual-only sources (check by hand)", [
        f"{name}: {reason.rstrip('.')}. Record last checked {day or 'never'}."
        f"{' STILL FETCHED: run sync --apply.' if still_active else ''}\n    {url}"
        for name, url, reason, day, still_active in report["manual"]])
    section("Records whose official page changed since they were checked",
            [f"{name}: change detected {day}" for name, day in report["changed"]])
    section(f"Records not checked for {STALE_DAYS} days or more",
            [f"{name}: last checked {day or 'never'}" for name, day in report["unchecked"]])
    section("Published records without a deadline", report["no_deadline"])
    return "\n".join(lines).rstrip()


def main(argv=None):
    argparse.ArgumentParser(prog="python -m pipeline.report", description=__doc__).parse_args(argv)
    try:
        from catalogue import bangkok_today
        from database import engine
        today = bangkok_today()
        manual = load_file(DEFAULT_FILE)[1]
        with Session(engine) as session:
            print(format_report(build_report(session, today, manual), today))
    except (SourcesError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        # Not a finding: there is no report to give.
        print("ERROR: Database operation failed. Check Docker/PostgreSQL and run: python -m alembic upgrade head",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
