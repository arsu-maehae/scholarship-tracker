"""What the v2 date check would have kept from a stored v3 run, without calling a model.

A run stores what it kept and what it refused, with each quote. The values that
reached the date check are the kept ones, those it refused, and a pair dropped
for being in the wrong order. The old check is then applied to them.

One limit: a value that fails the importer's validation never reaches the date
check, so a rule added to the importer applies to both sides of the comparison.
"""
from extraction import support
from extraction.checks import DATE_FIELDS, WRONG_ORDER, normalise
from import_catalogue_json import opens_after_deadline, parse_date


def as_v2(proposed, rejected, page_text):
    """{field: value} for a run's stored `proposed` and `rejected` and its snapshot text."""
    reached = dict(proposed)
    for field, entry in rejected.items():
        if entry["check"] == "support" or entry.get("reason") == WRONG_ORDER:
            reached[field] = entry
    page, kept = normalise(page_text), {}
    for field, entry in reached.items():
        value = entry["value"]
        if field in DATE_FIELDS and not support.states_date(page, normalise(entry["quote"]), parse_date(value)):
            continue
        if field == "intake_year" and not support.states_year(page, normalise(entry["quote"]), value):
            continue
        kept[field] = value
    opens, deadline = (parse_date(kept[name]) if name in kept else None for name in DATE_FIELDS)
    if opens_after_deadline(opens, deadline):
        for name in DATE_FIELDS:
            kept.pop(name)
    return kept
