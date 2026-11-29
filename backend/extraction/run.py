"""Draft proposals from the latest successful snapshot of each active official source.

Run from backend:
  python -m extraction.run --extractor pattern|gemini|ollama
         [--source-id N] [--limit N] [--force] [--dry-run]

Writes only extraction_runs. No catalogue fact, review state or last_checked changes.
"""
import argparse
from dataclasses import dataclass, field
from datetime import datetime, timezone
import os
import sys
import time

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from extraction import EXTRACTORS, PROMPT_VERSION, pattern
from extraction.checks import IdentityError, check_proposals
from extraction.inputs import build_input
from extraction.providers import (
    GEMINI_PAUSE, NOT_CONFIGURED, ConfigError, ProviderError, Reply, gemini_from_env, ollama_from_env,
)
from models import CatalogueSource, ExtractionRun, Scholarship, ScholarshipScheme, SourceSnapshot
from pipeline.run import positive


class RunError(ValueError):
    """A request the command cannot carry out."""


class Pattern:
    extractor = "pattern"
    model = "rules"

    def extract(self, source):
        return Reply(pattern.extract(source))


def active_sources(session, source_id=None):
    statement = (
        select(CatalogueSource.id, CatalogueSource.url, Scholarship.source_key, Scholarship.title,
               Scholarship.cycle, ScholarshipScheme.slug.label("scheme_slug"),
               ScholarshipScheme.name.label("scheme_name"))
        .join(Scholarship, CatalogueSource.scholarship_id == Scholarship.id)
        .join(ScholarshipScheme, Scholarship.scheme_id == ScholarshipScheme.id)
        .where(CatalogueSource.active, Scholarship.review_state != "archived")
        .order_by(CatalogueSource.id)
    )
    if source_id is not None:
        statement = statement.where(CatalogueSource.id == source_id)
    return session.execute(statement).all()


def latest_snapshot(session, source_id):
    """The newest snapshot that has text, or None."""
    return session.execute(
        select(SourceSnapshot.id, SourceSnapshot.text, SourceSnapshot.content_hash, SourceSnapshot.fetched_at)
        .where(SourceSnapshot.source_id == source_id, SourceSnapshot.content_hash.is_not(None),
               SourceSnapshot.text.is_not(None))
        .order_by(SourceSnapshot.fetched_at.desc(), SourceSnapshot.id.desc())
        .limit(1)
    ).first()


def cached_run(session, source_id, content_hash, provider, input_hash):
    """A successful run of the same source, page content, input, extractor, model and version."""
    return session.scalars(
        select(ExtractionRun)
        .join(SourceSnapshot, ExtractionRun.snapshot_id == SourceSnapshot.id)
        .where(SourceSnapshot.source_id == source_id, SourceSnapshot.content_hash == content_hash,
               ExtractionRun.extractor == provider.extractor, ExtractionRun.model == provider.model,
               ExtractionRun.prompt_version == PROMPT_VERSION, ExtractionRun.input_hash == input_hash,
               ExtractionRun.status == "ok")
        .order_by(ExtractionRun.id.desc())
        .limit(1)
    ).first()


@dataclass
class Totals:
    ok: int = 0
    failed: int = 0
    reused: int = 0
    skipped: int = 0
    would_call: int = 0
    proposed: int = 0
    quote_rejected: int = 0
    value_rejected: int = 0
    support_rejected: int = 0
    other_rejected: int = 0
    durations: list = field(default_factory=list)
    tokens_in: int | None = None
    tokens_out: int | None = None
    stopped: bool = False

    @property
    def quotes_verified(self):
        # A value is only validated, then checked for support, after its quote was found.
        return self.proposed + self.value_rejected + self.support_rejected

    def add(self, run):
        self.proposed += len(run.proposed)
        for item in run.rejected.values():
            name = {"quote": "quote_rejected", "value": "value_rejected",
                    "support": "support_rejected"}.get(item["check"], "other_rejected")
            setattr(self, name, getattr(self, name) + 1)

    def add_cost(self, run):
        self.durations.append(run.duration_ms)
        for name in ("tokens_in", "tokens_out"):
            if getattr(run, name) is not None:
                setattr(self, name, (getattr(self, name) or 0) + getattr(run, name))


def attempt(provider, source_input, snapshot_text, identity, clock):
    """Call one extractor and check its answer. Never raises for a bad answer."""
    values = {"status": "failed", "error": None, "proposed": {}, "rejected": {},
              "tokens_in": None, "tokens_out": None}
    fatal = False
    started = clock()
    try:
        reply = provider.extract(source_input)
        values["tokens_in"], values["tokens_out"] = reply.tokens_in, reply.tokens_out
        values["proposed"], values["rejected"] = check_proposals(reply.answer, snapshot_text, identity)
        values["status"] = "ok"
    except ProviderError as error:
        values["error"], fatal = str(error)[:500], error.fatal
        values["tokens_in"], values["tokens_out"] = error.tokens_in, error.tokens_out
    except IdentityError as error:
        values["error"] = f"The catalogue record would not pass the importer: {error}"[:500]
    except Exception as error:  # a fault on this one page or answer
        values["error"] = f"Unexpected error ({type(error).__name__})."
    values["duration_ms"] = round((clock() - started) * 1000)
    return values, fatal


def run(engine, provider, source_id=None, limit=None, force=False, dry_run=False, pause=0,
        sleep=time.sleep, clock=time.monotonic, now=lambda: datetime.now(timezone.utc), output=print):
    totals = Totals()
    with Session(engine) as session:
        sources = active_sources(session, source_id)
        if source_id is not None and not sources:
            raise RunError(f"No active source with id {source_id}")
        work = []
        for source in sources:
            name = source.source_key or source.title
            snapshot = latest_snapshot(session, source.id)
            if snapshot is None:
                reason = "no successful snapshot"
            elif not source.source_key:
                reason = "the record has no source_key"
            else:
                work.append((source, snapshot))
                continue
            totals.skipped += 1
            output(f"SKIPPED: source {source.id} {name}: {reason}")
    if source_id is not None and not work:
        raise RunError(f"Source {source_id} cannot be extracted")
    work = work[:limit]

    called = False
    for position, (source, snapshot) in enumerate(work, 1):
        source_input = build_input(source.title, source.scheme_name, snapshot.text)
        label = (f"[{position}/{len(work)}] source {source.id} {source.source_key}: "
                 f"input {len(source_input.text)} chars{' (page cut)' if source_input.truncated else ''}")
        with Session(engine) as session:
            cached = None if force else cached_run(
                session, source.id, snapshot.content_hash, provider, source_input.digest)
            if cached is not None:
                totals.reused += 1
                totals.add(cached)
                output(f"{label}: REUSED run {cached.id}")
                continue
        if dry_run:
            totals.would_call += 1
            output(f"{label}: would run")
            continue
        if called and pause:
            sleep(pause)
        called = True
        identity = {"source_key": source.source_key, "scheme_slug": source.scheme_slug,
                    "title": source.title, "cycle": source.cycle}
        started_at = now()
        # No transaction is open while a model answers.
        values, fatal = attempt(provider, source_input, snapshot.text, identity, clock)
        record = ExtractionRun(
            snapshot_id=snapshot.id, extractor=provider.extractor, model=provider.model,
            prompt_version=PROMPT_VERSION, input_hash=source_input.digest, input_chars=len(source_input.text),
            input_truncated=source_input.truncated, started_at=started_at, **values)
        with Session(engine, expire_on_commit=False) as session, session.begin():
            session.add(record)
        totals.add_cost(record)
        if record.status == "ok":
            totals.ok += 1
            totals.add(record)
            output(f"{label}: OK, {len(record.proposed)} proposed, {len(record.rejected)} rejected, "
                   f"{record.duration_ms} ms")
        else:
            totals.failed += 1
            output(f"{label}: FAILED: {record.error}")
        if fatal:
            totals.stopped = True
            output(f"STOPPED after {position} of {len(work)} sources; the rest were not requested.")
            break

    summarise(provider, totals, dry_run, output)
    return totals


def summarise(provider, totals, dry_run, output):
    head = f"{provider.extractor} ({provider.model}, {PROMPT_VERSION})"
    if dry_run:
        output(f"DRY RUN; nothing called or saved: {head}: {totals.would_call} would run, "
               f"{totals.reused} cached, {totals.skipped} skipped")
        return
    output(f"{head}: {totals.ok} ok, {totals.failed} failed, {totals.reused} reused, {totals.skipped} skipped")
    output(f"  fields proposed: {totals.proposed}; quotes verified: {totals.quotes_verified}; "
           f"quotes rejected: {totals.quote_rejected}; validation rejections: {totals.value_rejected}; "
           f"not stated in quote: {totals.support_rejected}; "
           f"other fields ignored: {totals.other_rejected} (successful and reused runs)")
    if totals.durations:
        average = sum(totals.durations) / len(totals.durations)
        tokens = ("not reported" if totals.tokens_in is None and totals.tokens_out is None
                  else f"{totals.tokens_in or 0} in, {totals.tokens_out or 0} out")
        output(f"  new runs: average {average:.0f} ms; tokens: {tokens}")


def make_provider(name, env):
    """A provider, or None when Gemini is not configured."""
    if name == "pattern":
        return Pattern()
    if name == "gemini":
        return gemini_from_env(env)
    return ollama_from_env(env)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m extraction.run", description=__doc__)
    parser.add_argument("--extractor", choices=EXTRACTORS, help="Defaults to LLM_PROVIDER from .env")
    parser.add_argument("--source-id", type=positive, help="Extract only this source")
    parser.add_argument("--limit", type=positive, help="Extract at most this many sources")
    parser.add_argument("--force", action="store_true", help="Run again even if a cached run exists")
    parser.add_argument("--dry-run", action="store_true", help="Show inputs and cache hits; call and write nothing")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(errors="replace")  # a Windows console cannot print every character
    try:
        from database import engine  # also loads .env
        name = args.extractor or os.environ.get("LLM_PROVIDER", "").strip().lower()
        if name not in EXTRACTORS:
            raise RunError("Choose --extractor pattern, gemini or ollama (or set LLM_PROVIDER in .env)")
        provider = make_provider(name, os.environ)
        if provider is None:
            print(NOT_CONFIGURED)
            return 0
        if name == "ollama":
            try:
                note = provider.select_model()
                if note:
                    print(note)
            except ConfigError:
                if not args.dry_run:
                    raise
                print("Ollama is not answering; cache hits are shown for the configured model name.")
        run(engine, provider, source_id=args.source_id, limit=args.limit, force=args.force,
            dry_run=args.dry_run, pause=GEMINI_PAUSE if name == "gemini" else 0)
    except (RunError, ConfigError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("ERROR: Database operation failed. Check Docker/PostgreSQL and run: python -m alembic upgrade head",
              file=sys.stderr)
        return 1
    # A page an extractor could not handle is a recorded result, not a failed command.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
