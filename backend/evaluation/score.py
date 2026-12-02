"""Scoring rules, with no database and no files. Fixed before any score was computed."""
from collections import Counter
from datetime import date, datetime

SCORED = ("application_opens", "application_deadline", "funding_category",
          "degree_levels", "countries", "intake_year", "call_status")
DATES = ("application_opens", "application_deadline")
LISTS = ("degree_levels", "countries")
OUTCOMES = ("correct", "wrong", "unsupported", "missed", "correct_silence")
# Two pages of one record gave different values. It matches nothing.
CONFLICT = "(two pages gave different values)"


def normalise_value(field, value):
    """A comparable form of a value, or None for nothing and "unknown"."""
    if value is None or value == CONFLICT:
        return value
    if field in LISTS:
        return frozenset(str(item).strip() for item in value) or None
    if field in DATES:
        if isinstance(value, datetime):
            value = value.date()
        if isinstance(value, date):
            return value.isoformat()
        text = str(value).strip()
        return date.fromisoformat(text).isoformat() if text else None
    if field == "intake_year":
        return int(value)
    text = str(value).strip().lower()
    return None if text in ("", "unknown") else text


def merge(field, values):
    """What one extractor said about one record, over all of that record's pages."""
    said = {normalise_value(field, value) for value in values} - {None}
    if not said:
        return None
    return said.pop() if len(said) == 1 else CONFLICT


def outcome(proposed, reference):
    """Both already normalised."""
    if proposed is None:
        return "correct_silence" if reference is None else "missed"
    if reference is None:
        return "unsupported"
    return "correct" if proposed == reference else "wrong"


def rates(outcomes):
    """Each rate as (numerator, denominator), so that small numbers stay visible."""
    n = Counter(outcomes)
    return {
        "precision": (n["correct"], n["correct"] + n["wrong"] + n["unsupported"]),
        "coverage": (n["correct"], n["correct"] + n["missed"]),
        # Stricter than coverage: a wrong answer counts against it.
        "of_known": (n["correct"], n["correct"] + n["wrong"] + n["missed"]),
        "silence": (n["correct_silence"], n["correct_silence"] + n["unsupported"]),
    }


def share(pair):
    top, bottom = pair
    return f"{top}/{bottom} ({round(100 * top / bottom)}%)" if bottom else "n/a (0 cases)"


def current_values(proposed):
    """{field: value} for the scored fields of a stored run."""
    return {field: entry["value"] for field, entry in proposed.items() if field in SCORED}


def rebuild_v1(proposed, rejected):
    """What a v2 run would have kept without the date check.

    v2 differs from v1 only by that check, and it stores what it rejected. The one
    rule that runs after it (an opening date after the deadline drops both) is
    applied again to the restored values.
    """
    values = current_values(proposed)
    for field, entry in rejected.items():
        if entry.get("check") == "support" and field in SCORED:
            values[field] = entry["value"]
    opens, deadline = (values.get(field) for field in DATES)
    if opens and deadline and opens > deadline:
        for field in DATES:
            values.pop(field, None)
    return values
