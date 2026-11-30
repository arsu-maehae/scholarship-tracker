from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ScholarshipScheme(Base):
    __tablename__ = "scholarship_schemes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True)


class Scholarship(Base):
    __tablename__ = "scholarships"

    __table_args__ = (
        CheckConstraint(
            "funding_category IN "
            "('full', 'tuition_only', 'partial', 'unknown')",
            name="ck_scholarships_funding",
        ),
        CheckConstraint(
            "call_status IN ('open', 'upcoming', 'closed', 'unknown')",
            name="ck_scholarships_call_status",
        ),
        CheckConstraint(
            "review_state IN "
            "('draft', 'needs_review', 'published', 'archived')",
            name="ck_scholarships_review_state",
        ),
        CheckConstraint(
            "application_opens <= application_deadline",
            name="ck_scholarships_application_dates",
        ),
        CheckConstraint(
            "checked_by IN ('owner', 'assistant')",
            name="ck_scholarships_checked_by",
        ),
        Index("ix_scholarships_application_deadline", "application_deadline"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("scholarship_schemes.id", ondelete="RESTRICT"),
        index=True,
    )

    source_key: Mapped[str | None] = mapped_column(
        String(200),
        unique=True,
        nullable=True,
    )

    title: Mapped[str] = mapped_column(String(250))
    cycle: Mapped[str | None] = mapped_column(String(100))
    intake_year: Mapped[int | None]
    description: Mapped[str | None] = mapped_column(Text)

    # Country codes such as GB, US and FI. None means unknown.
    countries: Mapped[list[str] | None] = mapped_column(ARRAY(String(2)))
    degree_levels: Mapped[list[str] | None] = mapped_column(
        ARRAY(String(40))
    )
    fields_of_study: Mapped[list[str] | None] = mapped_column(
        ARRAY(String(100))
    )

    funding_category: Mapped[str] = mapped_column(
        String(20), server_default="unknown"
    )
    funding_notes: Mapped[str | None] = mapped_column(Text)
    call_status: Mapped[str] = mapped_column(
        String(20), server_default="unknown"
    )
    review_state: Mapped[str] = mapped_column(
        String(20), server_default="draft"
    )

    official_url: Mapped[str | None] = mapped_column(Text)
    last_checked: Mapped[date | None] = mapped_column(Date)
    # Who did that check. None means the owner; 'assistant' is shown to readers.
    checked_by: Mapped[str | None] = mapped_column(String(10))

    # None means not confirmed. The deadline's time zone belongs in the note.
    application_opens: Mapped[date | None] = mapped_column(Date)
    application_deadline: Mapped[date | None] = mapped_column(Date)
    deadline_note: Mapped[str | None] = mapped_column(Text)

    # Who may apply, as the official page says. open_to_thai None means not
    # stated or not yet checked; it is not the same as False.
    open_to_thai: Mapped[bool | None]
    eligibility_note: Mapped[str | None] = mapped_column(Text)
    english_requirement: Mapped[str | None] = mapped_column(Text)

    # Set by the source pipeline when an official page changed after last_checked.
    # The record stays published; the importer clears it after a newer check.
    source_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class CatalogueSource(Base):
    """One official page that backs a catalogue record."""
    __tablename__ = 'catalogue_sources'
    __table_args__ = (
        UniqueConstraint('scholarship_id', 'url', name='uq_catalogue_sources_scholarship_url'),
        CheckConstraint("kind IN ('primary','funding','faq','other')", name='ck_catalogue_sources_kind'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    scholarship_id: Mapped[int] = mapped_column(ForeignKey('scholarships.id', ondelete='CASCADE'))
    url: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(20))
    active: Mapped[bool] = mapped_column(server_default=true())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SourceSnapshot(Base):
    """One fetch attempt. content_hash and text are empty when it failed.

    text is also empty when the hash equals the previous successful snapshot's.
    """
    __tablename__ = 'source_snapshots'
    __table_args__ = (Index('ix_source_snapshots_source_fetched', 'source_id', 'fetched_at'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey('catalogue_sources.id', ondelete='CASCADE'))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    http_status: Mapped[int | None]
    final_url: Mapped[str | None] = mapped_column(Text)
    content_type: Mapped[str | None] = mapped_column(String(100))
    content_hash: Mapped[str | None] = mapped_column(String(64))
    text: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)


class ExtractionRun(Base):
    """One extractor's proposals for one snapshot. A draft for review, never a catalogue fact."""
    __tablename__ = 'extraction_runs'
    __table_args__ = (
        CheckConstraint("extractor IN ('pattern','gemini','ollama')", name='ck_extraction_runs_extractor'),
        CheckConstraint("status IN ('ok','failed')", name='ck_extraction_runs_status'),
        Index('ix_extraction_runs_snapshot_extractor', 'snapshot_id', 'extractor'),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey('source_snapshots.id', ondelete='CASCADE'))
    extractor: Mapped[str] = mapped_column(String(20))
    model: Mapped[str] = mapped_column(String(100))
    prompt_version: Mapped[str] = mapped_column(String(40))
    # SHA-256 of the exact input, so a corrected title or scheme name is not served from the cache.
    input_hash: Mapped[str] = mapped_column(String(64))
    input_chars: Mapped[int]
    input_truncated: Mapped[bool]
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    duration_ms: Mapped[int]
    status: Mapped[str] = mapped_column(String(10))
    error: Mapped[str | None] = mapped_column(Text)
    # field -> {value, quote}; rejected entries also carry the reason and the failed check.
    proposed: Mapped[dict] = mapped_column(JSON().with_variant(JSONB(), 'postgresql'))
    rejected: Mapped[dict] = mapped_column(JSON().with_variant(JSONB(), 'postgresql'))
    tokens_in: Mapped[int | None]
    tokens_out: Mapped[int | None]


class Application(Base):
    __tablename__ = 'applications'
    __table_args__ = (CheckConstraint("status IN ('researching','preparing','submitted','result_received','withdrawn')", name='ck_application_status'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(250))
    provider: Mapped[str | None] = mapped_column(String(250))
    source_url: Mapped[str | None] = mapped_column(Text)
    cycle: Mapped[str | None] = mapped_column(String(100))
    programme: Mapped[str | None] = mapped_column(Text)
    intake: Mapped[str | None] = mapped_column(Text)
    destination: Mapped[str | None] = mapped_column(Text)
    degree: Mapped[str | None] = mapped_column(Text)
    funding: Mapped[str | None] = mapped_column(Text)
    eligibility: Mapped[str | None] = mapped_column(Text)
    english: Mapped[str | None] = mapped_column(Text)
    obligations: Mapped[str | None] = mapped_column(Text)
    deadline_details: Mapped[str | None] = mapped_column(Text)
    documents: Mapped[str | None] = mapped_column(Text)
    application_steps: Mapped[str | None] = mapped_column(Text)
    application_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), server_default='researching')
    notes: Mapped[str | None] = mapped_column(Text)
    next_action: Mapped[str | None] = mapped_column(Text)
    archived: Mapped[bool] = mapped_column(server_default='false')
    submission_date: Mapped[date | None] = mapped_column(Date)
    interview_date: Mapped[date | None] = mapped_column(Date)
    outcome: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ApplicationDeadline(Base):
    __tablename__ = 'application_deadlines'
    __table_args__ = (CheckConstraint("kind IN ('official','personal')", name='ck_deadline_kind'),)
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey('applications.id', ondelete='CASCADE'), index=True)
    label: Mapped[str] = mapped_column(String(250))
    kind: Mapped[str] = mapped_column(String(20))
    due_date: Mapped[date | None] = mapped_column(Date)
    due_time: Mapped[str | None] = mapped_column(String(20))
    timezone: Mapped[str | None] = mapped_column(String(100))


class ApplicationTask(Base):
    __tablename__ = 'application_tasks'
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey('applications.id', ondelete='CASCADE'), index=True)
    title: Mapped[str] = mapped_column(String(250))
    due_date: Mapped[date | None] = mapped_column(Date)
    completed: Mapped[bool] = mapped_column(server_default='false')

class ApplicationSource(Base):
    __tablename__ = 'application_sources'
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey('applications.id', ondelete='CASCADE'), index=True)
    source_url: Mapped[str | None] = mapped_column(Text)
    source_text: Mapped[str] = mapped_column(Text)
    evidence_json: Mapped[str] = mapped_column(Text)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
