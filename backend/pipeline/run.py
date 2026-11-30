"""Fetch active official sources, store a snapshot of each attempt and flag changes.

Run from backend:
  python -m pipeline.run [--source-id N] [--limit N] [--dry-run]

A change sets scholarships.source_changed_at. It never changes review_state, so a
published record stays visible and shows a notice until it is checked again.
"""
import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import sys

from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from import_catalogue_json import CATALOGUE_LOCK
from local_time import bangkok_date
from models import CatalogueSource, Scholarship, SourceSnapshot
from pipeline.official_page import FetchError
from pipeline.politeness import Politeness
from pipeline.text import content_hash, visible_text

MAX_STORED_TEXT = 200_000  # characters kept; the hash always covers the whole page
MIN_TEXT = 200  # less than this is an empty shell or a block page, not content
SAMPLE_BYTES = 8192  # raw HTML kept when a page has too little text, for diagnosis
OUTCOMES = ("baseline", "unchanged", "changed", "failed")


class RunError(ValueError):
    """A request the command cannot carry out."""


@dataclass
class Attempt:
    http_status: int | None = None
    final_url: str | None = None
    content_type: str | None = None
    content_hash: str | None = None
    text: str | None = None
    error: str | None = None


def summary_line(error):
    """The reason, without any HTML sample stored under it."""
    return error.split("\n", 1)[0]


def too_little_text(characters, body):
    """The reason on the first line, then the start of the raw HTML."""
    sample = body[:SAMPLE_BYTES]
    return (f"Almost no visible text ({characters} characters from {len(body)} bytes of HTML); the page may need "
            f"JavaScript or have refused automated requests.\n--- first {len(sample)} bytes of HTML ---\n"
            # PostgreSQL text cannot hold NUL, and undecodable bytes are replaced.
            + sample.decode("utf-8", errors="replace").replace("\x00", ""))


def take_snapshot(url, fetch):
    """Always returns an Attempt: one bad page must not stop the run."""
    attempt = Attempt()
    try:
        page = fetch(url)
        attempt.http_status, attempt.final_url = page.status, page.final_url
        attempt.content_type = page.content_type[:100]
        content = visible_text(page.body, page.charset)
        if len(content) < MIN_TEXT:
            attempt.error = too_little_text(len(content), page.body)
        else:
            attempt.content_hash = content_hash(content)
            attempt.text = content[:MAX_STORED_TEXT]
    except FetchError as error:
        attempt.http_status, attempt.final_url = error.status, error.final_url
        attempt.content_type = error.content_type and error.content_type[:100]
        attempt.error = str(error)[:500]
    except Exception as error:  # a parser or library fault on this one page
        attempt.error = f"Unexpected error ({type(error).__name__})."
    return attempt


def compare(new_hash, previous, last_checked):
    """previous is the last successful snapshot of this source, or None.

    Only a snapshot taken on or after the day of the last check is comparable.
    Otherwise this one is a new baseline.
    """
    if previous is None or (last_checked is not None and bangkok_date(previous.fetched_at) < last_checked):
        return "baseline"
    return "unchanged" if previous.content_hash == new_hash else "changed"


def active_sources(session, source_id=None, limit=None):
    statement = (
        select(CatalogueSource.id, CatalogueSource.url, CatalogueSource.kind,
               Scholarship.id.label("scholarship_id"), Scholarship.source_key)
        .join(Scholarship, CatalogueSource.scholarship_id == Scholarship.id)
        .where(CatalogueSource.active, Scholarship.review_state != "archived")
        .order_by(CatalogueSource.id)
    )
    if source_id is not None:
        statement = statement.where(CatalogueSource.id == source_id)
    if limit is not None:
        statement = statement.limit(limit)
    return session.execute(statement).all()


def record_attempt(session, source, attempt, fetched_at, dry_run):
    """Compare with the previous snapshot and, unless dry_run, store this one."""
    scholarship = session.get(Scholarship, source.scholarship_id)
    outcome, flagged, previous = "failed", False, None
    if attempt.content_hash is not None:
        previous = session.execute(
            select(SourceSnapshot.content_hash, SourceSnapshot.fetched_at)
            .where(SourceSnapshot.source_id == source.id, SourceSnapshot.content_hash.is_not(None))
            .order_by(SourceSnapshot.fetched_at.desc(), SourceSnapshot.id.desc())
            .limit(1)
        ).first()
        outcome = compare(attempt.content_hash, previous, scholarship.last_checked)
        # "Changed after our last check" means nothing for a record never checked.
        flagged = outcome == "changed" and scholarship.last_checked is not None
    if not dry_run:
        values = dict(vars(attempt))
        if previous is not None and previous.content_hash == attempt.content_hash:
            # The text is already stored with an earlier snapshot of this source,
            # so the newest stored text is always the page as it is now.
            values["text"] = None
        session.add(SourceSnapshot(source_id=source.id, fetched_at=fetched_at, **values))
        if flagged:
            scholarship.source_changed_at = fetched_at
    return outcome, flagged


def run(engine, fetch, source_id=None, limit=None, dry_run=False,
        now=lambda: datetime.now(timezone.utc), output=print):
    with Session(engine) as session:
        sources = active_sources(session, source_id, limit)
    if source_id is not None and not sources:
        raise RunError(f"No active source with id {source_id}")
    counts = dict.fromkeys(OUTCOMES, 0)
    flagged_records = set()
    for position, source in enumerate(sources, 1):
        # Fetch outside any transaction: a slow site must not hold a database lock.
        attempt = take_snapshot(source.url, fetch)
        fetched_at = now()
        with Session(engine) as session, session.begin():
            if not dry_run and engine.dialect.name == "postgresql":
                # Wait for a running import, so last_checked cannot move under us.
                session.execute(text(f"SELECT pg_advisory_xact_lock({CATALOGUE_LOCK})"))
            outcome, flagged = record_attempt(session, source, attempt, fetched_at, dry_run)
        counts[outcome] += 1
        if flagged:
            flagged_records.add(source.scholarship_id)
        name = source.source_key or f"scholarship {source.scholarship_id}"
        output(f"[{position}/{len(sources)}] {outcome.upper()}: source {source.id} {name} [{source.kind}] {source.url}")
        if attempt.error:
            status = f"HTTP {attempt.http_status}; " if attempt.http_status else ""
            output(f"  {status}{summary_line(attempt.error)}")
        if attempt.final_url and attempt.final_url != source.url:
            output(f"  redirected to {attempt.final_url}")
    summary = ", ".join(f"{count} {outcome}" for outcome, count in counts.items())
    output(f"{'DRY RUN; nothing saved' if dry_run else 'SAVED'}: {len(sources)} sources: {summary}; "
           f"{len(flagged_records)} records {'would be ' if dry_run else ''}flagged")
    return counts


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pipeline.run", description=__doc__)
    parser.add_argument("--source-id", type=positive, help="Fetch only this source")
    parser.add_argument("--limit", type=positive, help="Fetch at most this many sources")
    parser.add_argument("--dry-run", action="store_true", help="Fetch and report, but write nothing")
    args = parser.parse_args(argv)
    try:
        from database import engine
        run(engine, Politeness().fetch, source_id=args.source_id, limit=args.limit, dry_run=args.dry_run)
    except RunError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("ERROR: Database operation failed. Check Docker/PostgreSQL and run: python -m alembic upgrade head",
              file=sys.stderr)
        return 1
    # A page that could not be fetched is a recorded result, not a failed run.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
