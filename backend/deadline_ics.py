"""Build the calendar file (RFC 5545) for one confirmed application deadline.

The event is all-day on the recorded date: a time of day would need a time zone,
and the catalogue only describes that in deadline_note.
"""
from datetime import date, datetime, timedelta, timezone
import re

CONFIRM = "Confirm the deadline on the official website before relying on it"
LINE_OCTETS = 75


def plain(value: str) -> str:
    """One kind of line break, and no other control characters."""
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", value)


def escape_text(value: str) -> str:
    """RFC 5545 3.3.11. Backslash goes first so later escapes are not doubled."""
    return (plain(value).replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def fold(line: str) -> str:
    """RFC 5545 3.1: at most 75 octets a line, never splitting a UTF-8 character.

    A continuation starts with a space, which counts towards its 75.
    """
    parts, current, size = [], "", 0
    for character in line:
        width = len(character.encode("utf-8"))
        if size + width > LINE_OCTETS:
            parts.append(current)
            current, size = " ", 1
        current += character
        size += width
    return "\r\n".join([*parts, current])


def date_value(day: date) -> str:
    return f"{day.year:04d}{day.month:02d}{day.day:02d}"


def file_name(source_key: str | None, scholarship_id: int) -> str:
    """ASCII only, so it is safe inside the Content-Disposition header."""
    slug = re.sub(r"[^a-z0-9]+", "-", source_key or "").strip("-")
    return f"deadline-{slug or scholarship_id}.ics"


def build_calendar(*, scholarship_id: int, source_key: str | None, title: str, deadline: date,
                   deadline_note: str | None, official_url: str | None,
                   now: datetime | None = None) -> str:
    stamp = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    # source_key is the same in every database; the numeric id is not.
    uid = f"deadline-{source_key or f'id-{scholarship_id}'}@scholarship-tracker"
    description = "\n".join(part for part in (
        deadline_note,
        f"Official page: {official_url}" if official_url else None,
        CONFIRM,
    ) if part)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Scholarship Tracker//Application deadlines//EN",
        "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:{escape_text(uid)}",
        f"DTSTAMP:{stamp:%Y%m%dT%H%M%SZ}",
        f"DTSTART;VALUE=DATE:{date_value(deadline)}",
    ]
    if deadline < date.max:
        # The end date of an all-day event is the day after it.
        lines.append(f"DTEND;VALUE=DATE:{date_value(deadline + timedelta(days=1))}")
    lines.append(f"SUMMARY:{escape_text(f'Deadline: {title}')}")
    lines.append(f"DESCRIPTION:{escape_text(description)}")
    if official_url:
        # A URI value is not text-escaped; it only must not break the line.
        lines.append(f"URL:{plain(official_url).replace(chr(10), '')}")
    lines += ["TRANSP:TRANSPARENT", "END:VEVENT", "END:VCALENDAR"]
    return "".join(f"{fold(line)}\r\n" for line in lines)
