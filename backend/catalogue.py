"""Public, read-only catalogue search. Only published records are ever returned."""
from datetime import date, datetime, timedelta
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Path, Query, Response
from pydantic import StringConstraints
from sqlalchemy import case, func, literal_column, or_, select
from sqlalchemy.orm import Session

from database import engine
from deadline_ics import build_calendar, file_name
from models import Scholarship, ScholarshipScheme

router = APIRouter(prefix="/api")

# One message for missing and unpublished records, so hidden ones stay undiscoverable.
NOT_PUBLIC = "This scholarship is not in the public catalogue"
NO_DEADLINE = "No confirmed deadline"

# Trimmed keyword text. PostgreSQL cannot store a NUL character, so reject it here.
Keywords = Annotated[str, StringConstraints(
    strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[^\x00]*$")]

# SQL constants: these functions need real regconfig and "char" types, not bound text.
ENGLISH = literal_column("'english'::regconfig")


def bangkok_today() -> date:
    """The one definition of "today" for catalogue deadlines; tests replace it.

    Each deadline's own time zone is described in deadline_note.
    """
    return datetime.now(ZoneInfo("Asia/Bangkok")).date()


def search_document():
    """The text searched by q; title and scheme name rank above the longer text.

    The scheme name comes through the join, so it is never copied onto scholarships.
    There is deliberately no GIN index: at about 25 records it gives no benefit, and
    an index covers one table, so it could not serve this two-table document. If the
    catalogue passes a few thousand records, revisit with a stored search column or
    by searching the two tables in separate paths.
    """
    def weighted(column, weight):
        vector = func.to_tsvector(ENGLISH, func.coalesce(column, ""))
        return func.setweight(vector, literal_column(f"'{weight}'"))

    return (
        weighted(Scholarship.title, "A")
        .op("||")(weighted(ScholarshipScheme.name, "A"))
        .op("||")(weighted(Scholarship.description, "B"))
        .op("||")(weighted(Scholarship.funding_notes, "B"))
    )


def published_scholarships():
    """Published records with their scheme: the only rows the public routes may see."""
    return (
        select(Scholarship, ScholarshipScheme.name, ScholarshipScheme.slug)
        .join(ScholarshipScheme, Scholarship.scheme_id == ScholarshipScheme.id)
        .where(Scholarship.review_state == "published")
    )


def public_item(scholarship, scheme_name, scheme_slug, normalized_field=None,
                thai_filter=False) -> dict:
    """The fields shared by the list and detail responses."""
    return {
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
        "open_to_thai": scholarship.open_to_thai,
        "eligibility_note": scholarship.eligibility_note,
        "english_requirement": scholarship.english_requirement,
        # The filter never returns False records, so anything not True is unverified.
        "eligibility_match": (
            "not_filtered" if not thai_filter
            else "confirmed" if scholarship.open_to_thai is True
            else "unverified"
        ),
        "funding_category": scholarship.funding_category,
        "funding_notes": scholarship.funding_notes,
        "call_status": scholarship.call_status,
        "official_url": scholarship.official_url,
        "last_checked": scholarship.last_checked,
        "checked_by": scholarship.checked_by,
        "application_opens": scholarship.application_opens,
        "application_deadline": scholarship.application_deadline,
        "deadline_note": scholarship.deadline_note,
        "source_changed_since_check": scholarship.source_changed_at is not None,
    }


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
    q: Annotated[Keywords | None, Query(
        description="Keywords in the title, scheme name, description or funding notes. "
                    'Supports "quoted phrases", or, and -excluded words.',
    )] = None,
    country: str | None = Query(default=None, pattern=r"^[A-Za-z]{2}$"),
    degree: Literal["bachelor", "master", "phd", "master_phd"] | None = None,
    field: str | None = Query(default=None, min_length=1, max_length=100),
    include_unknown_fields: bool = Query(
        default=False,
        description="With a field filter, also return unrecorded fields as unverified possibilities, not confirmed matches.",
    ),
    open_to_thai: bool = Query(
        default=False,
        description="Only records recorded as open to Thai nationals. False means no filter.",
    ),
    include_unstated_eligibility: bool = Query(
        default=False,
        description="With open_to_thai, also return records where this is not recorded, as unverified possibilities. Records recorded as not open are never included.",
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
    statement = published_scholarships()
    rank = []

    if q is not None:
        document = search_document()
        keywords = func.websearch_to_tsquery(ENGLISH, q)
        statement = statement.where(document.op("@@")(keywords))
        rank = [func.ts_rank(document, keywords).desc()]

    if country:
        statement = statement.where(Scholarship.countries.contains([country.upper()]))

    if degree:
        statement = statement.where(Scholarship.degree_levels.contains([degree]))

    normalized_field = field.strip().lower() if field is not None else None
    if normalized_field == "":
        raise HTTPException(status_code=422, detail="Field must not be blank")

    field_order = []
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
        field_order = [case((exact_field, 0), else_=1)]

    eligibility_order = []
    if open_to_thai:
        confirmed = Scholarship.open_to_thai.is_(True)
        statement = statement.where(
            or_(confirmed, Scholarship.open_to_thai.is_(None))
            if include_unstated_eligibility else confirmed
        )
        eligibility_order = [case((confirmed, 0), else_=1)]

    if funding:
        statement = statement.where(Scholarship.funding_category == funding)

    if scheme:
        statement = statement.where(ScholarshipScheme.slug == scheme)

    if intake_year is not None:
        statement = statement.where(Scholarship.intake_year == intake_year)

    # Relevance: best keyword match, then exact field match, then confirmed
    # eligibility, then id.
    ordering = [*rank, *field_order, *eligibility_order, Scholarship.id]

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

        items = [public_item(*row, normalized_field, open_to_thai) for row in rows]

    return {"total": total, "limit": limit, "offset": offset, "items": items}


@router.get("/scholarships/{scholarship_id}")
def get_scholarship(
    scholarship_id: Annotated[int, Path(ge=1, le=2_147_483_647)],
) -> dict:
    """One published record: every list field plus the description."""
    statement = published_scholarships().where(Scholarship.id == scholarship_id)
    with Session(engine) as session:
        row = session.execute(statement).first()
        if row is None:
            raise HTTPException(status_code=404, detail=NOT_PUBLIC)
        return public_item(*row) | {"description": row[0].description}


@router.get("/scholarships/{scholarship_id}/deadline.ics", response_class=Response)
def deadline_calendar(
    scholarship_id: Annotated[int, Path(ge=1, le=2_147_483_647)],
) -> Response:
    """The confirmed deadline of one published record, as a calendar file."""
    statement = published_scholarships().where(Scholarship.id == scholarship_id)
    with Session(engine) as session:
        row = session.execute(statement).first()
        if row is None:
            raise HTTPException(status_code=404, detail=NOT_PUBLIC)
        scholarship = row[0]
        if scholarship.application_deadline is None:
            raise HTTPException(status_code=404, detail=NO_DEADLINE)
        body = build_calendar(
            scholarship_id=scholarship.id, source_key=scholarship.source_key,
            title=scholarship.title, deadline=scholarship.application_deadline,
            deadline_note=scholarship.deadline_note, official_url=scholarship.official_url,
        )
        name = file_name(scholarship.source_key, scholarship.id)
    # Starlette adds "; charset=utf-8" to text media types.
    return Response(body, media_type="text/calendar",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
