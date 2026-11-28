"""Public, read-only catalogue search. Only published records are ever returned."""
from datetime import date, datetime, timedelta
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session

from database import engine
from models import Scholarship, ScholarshipScheme

router = APIRouter(prefix="/api")


def bangkok_today() -> date:
    """The one definition of "today" for catalogue deadlines; tests replace it.

    Each deadline's own time zone is described in deadline_note.
    """
    return datetime.now(ZoneInfo("Asia/Bangkok")).date()


@router.get("/schemes")
def list_schemes() -> list[dict[str, int | str]]:
    statement = select(ScholarshipScheme).order_by(ScholarshipScheme.name)
    with Session(engine) as session:
        return [
            {"id": scheme.id, "name": scheme.name, "slug": scheme.slug}
            for scheme in session.scalars(statement)
        ]


@router.get("/filter-options")
def filter_options() -> dict:
    """Indexed fields only, deduplicated across published catalogue records."""
    statement = select(Scholarship.fields_of_study).where(
        Scholarship.review_state == "published"
    )
    with Session(engine) as session:
        fields = sorted({
            value.strip().lower()
            for values in session.scalars(statement)
            for value in (values or [])
            if value and value.strip()
        })
    return {"fields": fields}


@router.get("/scholarships")
def search_scholarships(
    country: str | None = Query(default=None, pattern=r"^[A-Za-z]{2}$"),
    degree: Literal["bachelor", "master", "phd", "master_phd"] | None = None,
    field: str | None = Query(default=None, min_length=1, max_length=100),
    include_unknown_fields: bool = Query(
        default=False,
        description="With a field filter, also return unrecorded fields as unverified possibilities, not confirmed matches.",
    ),
    funding: Literal["full", "tuition_only", "partial", "unknown"] | None = None,
    scheme: str | None = Query(default=None, max_length=100),
    intake_year: int | None = Query(default=None, ge=1900, le=2200),
    closing_within_days: int | None = Query(
        default=None, ge=1, le=365,
        description="Deadline from today to today plus this many days. Unknown deadlines are excluded.",
    ),
    hide_past_deadlines: bool = Query(
        default=False,
        description="Remove deadlines before today. Unknown deadlines stay.",
    ),
    sort: Literal["relevance", "deadline"] = "relevance",
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> dict:
    statement = (
        select(Scholarship, ScholarshipScheme.name, ScholarshipScheme.slug)
        .join(ScholarshipScheme, Scholarship.scheme_id == ScholarshipScheme.id)
        .where(Scholarship.review_state == "published")
    )

    if country:
        statement = statement.where(Scholarship.countries.contains([country.upper()]))

    if degree:
        statement = statement.where(Scholarship.degree_levels.contains([degree]))

    normalized_field = field.strip().lower() if field is not None else None
    if normalized_field == "":
        raise HTTPException(status_code=422, detail="Field must not be blank")

    ordering = [Scholarship.id]
    if normalized_field:
        exact_field = Scholarship.fields_of_study.contains([normalized_field])
        missing_fields = or_(
            Scholarship.fields_of_study.is_(None),
            func.cardinality(Scholarship.fields_of_study) == 0,
        )
        statement = statement.where(
            or_(exact_field, missing_fields) if include_unknown_fields else exact_field
        )
        # Exact recorded matches first; unknowns remain visibly unverified.
        ordering = [case((exact_field, 0), else_=1), Scholarship.id]

    if funding:
        statement = statement.where(Scholarship.funding_category == funding)

    if scheme:
        statement = statement.where(ScholarshipScheme.slug == scheme)

    if intake_year is not None:
        statement = statement.where(Scholarship.intake_year == intake_year)

    today = bangkok_today()
    deadline = Scholarship.application_deadline

    if closing_within_days is not None:
        # A NULL deadline never satisfies BETWEEN, so unknowns drop out here only.
        statement = statement.where(
            deadline.between(today, today + timedelta(days=closing_within_days))
        )

    if hide_past_deadlines:
        statement = statement.where(or_(deadline.is_(None), deadline >= today))

    if sort == "deadline":
        # Upcoming (soonest first), then past (most recent first), then unknown.
        upcoming, past = deadline >= today, deadline < today
        ordering = [
            case((upcoming, 0), (past, 1), else_=2),
            case((upcoming, deadline)).asc(),
            case((past, deadline)).desc(),
            Scholarship.id,
        ]

    with Session(engine) as session:
        total = session.scalar(select(func.count()).select_from(statement.subquery()))
        rows = session.execute(
            statement.order_by(*ordering).offset(offset).limit(limit)
        ).all()

        items = [
            {
                "id": scholarship.id,
                "source_key": scholarship.source_key,
                "title": scholarship.title,
                "scheme": {"name": scheme_name, "slug": scheme_slug},
                "cycle": scholarship.cycle,
                "intake_year": scholarship.intake_year,
                "countries": scholarship.countries,
                "degree_levels": scholarship.degree_levels,
                "fields_of_study": scholarship.fields_of_study,
                "field_match": (
                    "not_filtered" if normalized_field is None
                    else "exact" if normalized_field in (scholarship.fields_of_study or [])
                    else "unverified"
                ),
                "funding_category": scholarship.funding_category,
                "funding_notes": scholarship.funding_notes,
                "call_status": scholarship.call_status,
                "official_url": scholarship.official_url,
                "last_checked": scholarship.last_checked,
                "application_opens": scholarship.application_opens,
                "application_deadline": scholarship.application_deadline,
                "deadline_note": scholarship.deadline_note,
            }
            for scholarship, scheme_name, scheme_slug in rows
        ]

    return {"total": total, "limit": limit, "offset": offset, "items": items}
