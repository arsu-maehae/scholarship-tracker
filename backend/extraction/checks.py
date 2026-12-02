"""The guardrails every extractor's answer goes through, whoever produced it.

1. Only the eight extracted fields are accepted; identity fields come from the record.
2. A value needs a quote that appears in the snapshot text (whitespace aside).
3. A value must pass the importer's own validate_document().
4. A date's quote must state that day, month and year; an intake year's quote
   must contain that year.

The quote check proves the quote is on the page, and rule 4 covers only dates
and the intake year. Neither shows that the quote is about the right thing.
"""
import unicodedata

from extraction import FIELDS
from extraction.support_v3 import states_date, states_year
from import_catalogue_json import CatalogueError, opens_after_deadline, parse_date, validate_document

DATE_FIELDS = ("application_opens", "application_deadline")
IDENTITY = ("source_key", "scheme_slug", "title", "cycle")
WRONG_ORDER = "application_opens is later than application_deadline"
MIN_QUOTE = 3
MAX_KEPT_CHARS = 2000  # how much of a rejected value or quote is stored
MAX_UNKNOWN_FIELDS = 20
UNKNOWN_MEANS_NOTHING = ("funding_category", "call_status")


class IdentityError(ValueError):
    """The catalogue record itself would not pass the importer."""


def normalise(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def storable(value, depth=0):
    """Model output made safe for JSONB: no NUL or lone surrogate, bounded size and depth."""
    if isinstance(value, str):
        return value.replace("\x00", "").encode("utf-8", errors="replace").decode("utf-8")[:MAX_KEPT_CHARS]
    if isinstance(value, (bool, int, float)) or value is None:
        return value
    if depth >= 3:
        return "(nested too deeply)"
    if isinstance(value, list):
        return [storable(item, depth + 1) for item in value[:50]]
    if isinstance(value, dict):
        return {storable(str(key), depth + 1): storable(item, depth + 1) for key, item in list(value.items())[:20]}
    return storable(str(value), depth)


def validated(identity, values):
    """The importer's cleaned record, or CatalogueError."""
    document = {"schema_version": 1, "scholarships": [{**identity, **values}]}
    return validate_document(document)[0]


def is_empty(field, value):
    """An answer that says nothing is not a proposal and is not counted as a rejection."""
    if value is None or value == []:
        return True
    if isinstance(value, str):
        stripped = value.strip().lower()
        return not stripped or stripped in ("null", "n/a") or (
            stripped == "unknown" and field != "degree_levels")
    return False


def check_proposals(answer, snapshot_text, identity):
    """answer is {field: {value, quote}}. Return (proposed, rejected)."""
    if not isinstance(answer, dict):
        raise TypeError("the answer is not an object")
    identity = {name: identity[name] for name in IDENTITY}
    try:
        validated(identity, {})
    except CatalogueError as error:
        raise IdentityError(str(error)) from None

    page = normalise(snapshot_text)
    proposed, rejected = {}, {}

    def reject(field, value, quote, check, reason):
        # The importer's messages can repeat the value, so the reason is cleaned too.
        rejected[storable(field)[:100]] = {
            "value": storable(value), "quote": storable(quote), "check": check, "reason": storable(reason)[:500]}

    unknown = [name for name in answer if name not in FIELDS]
    for name in unknown[:MAX_UNKNOWN_FIELDS]:
        reject(name, answer[name], None, "field", "not an extracted field; ignored")

    for field in FIELDS:
        entry = answer.get(field)
        if entry is None or entry == {}:
            continue
        if not isinstance(entry, dict) or "value" not in entry:
            reject(field, entry, None, "value", "expected an object with value and quote")
            continue
        value, quote = entry["value"], entry.get("quote")
        if isinstance(value, str):
            value = value.strip()
        if is_empty(field, value) or (field in UNKNOWN_MEANS_NOTHING and value == "unknown"):
            continue
        if not isinstance(quote, str) or len(normalise(quote)) < MIN_QUOTE:
            reject(field, value, quote, "quote", "no evidence quote")
            continue
        if normalise(quote) not in page:
            reject(field, value, quote, "quote", "the quote is not in the snapshot text")
            continue
        # Only free text can reach the database with these; the other fields are enums, codes or dates.
        if isinstance(value, str) and len(value) <= MAX_KEPT_CHARS and storable(value) != value:
            reject(field, value, quote, "value", "contains characters that cannot be stored")
            continue
        try:
            record = validated(identity, {field: value})
        except CatalogueError as error:
            reject(field, value, quote, "value", str(error).removeprefix("Record 1: "))
            continue
        clean = record[field]
        stored = clean.isoformat() if hasattr(clean, "isoformat") else clean
        if field in DATE_FIELDS and not states_date(page, normalise(quote), parse_date(stored)):
            reject(field, stored, quote, "support", "quote does not state this date")
            continue
        if field == "intake_year" and not states_year(page, normalise(quote), stored):
            reject(field, stored, quote, "support", "quote does not state this year")
            continue
        proposed[field] = {"value": stored, "quote": storable(quote)}

    dates = [proposed.get(name) for name in DATE_FIELDS]
    if all(dates) and opens_after_deadline(*(parse_date(item["value"]) for item in dates)):
        for name in DATE_FIELDS:
            item = proposed.pop(name)
            reject(name, item["value"], item["quote"], "value", WRONG_ORDER)

    # The accepted values together must also be a record the importer would take.
    validated(identity, {name: item["value"] for name, item in proposed.items()})
    return proposed, rejected
