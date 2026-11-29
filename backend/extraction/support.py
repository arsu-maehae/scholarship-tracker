"""Does a quote actually state the date or year proposed from it?

Added with v2-date-support, after the first real run: Gemma proposed dates whose
quotes gave no day or no year. A date needs its day, month and year inside the
quote, with month names in English. This does not show that the date is the right
one, only that it was not filled in.

The dates are found in the page and must lie inside the quote, so a quote cut
from the middle of "13 March 2027" does not state 3 March.
"""
from datetime import date
import re

MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december")
MONTH = (r"(?P<month>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
         r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b\.?")
DAY = r"(?P<day>\d{1,2})(?:st|nd|rd|th)?"
YEAR = r"(?P<year>\d{4})(?!\d)"

NAMED = (
    # 3 March 2027, 3rd of March, 2027, 03-Mar-2027
    re.compile(rf"(?<!\d){DAY}(?:\s+of\s+|[\s-]+){MONTH},?[\s-]*{YEAR}", re.I),
    # March 3, 2027, Mar. 3rd 2027
    re.compile(rf"\b{MONTH}\s*(?:the\s+)?{DAY}(?!\d)(?:\s*,\s*|\s+){YEAR}", re.I),
)
# 2027-03-03, 2027/03/03
YEAR_FIRST = re.compile(r"(?<!\d)(\d{4})([-/.])(\d{1,2})\2(\d{1,2})(?!\d)")
# 03/03/2027, 3.3.2027, 15-03-2027
YEAR_LAST = re.compile(r"(?<!\d)(\d{1,2})([-/.])(\d{1,2})\2(\d{4})(?!\d)")
ANY_YEAR = re.compile(r"(?<!\d)\d{4}(?!\d)")


def real_date(year, month, day):
    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        return None


def dates_in(text):
    """(start, end, date) for every full date written in text."""
    for pattern in NAMED:
        for match in pattern.finditer(text):
            month = next(i for i, name in enumerate(MONTHS, 1) if name.startswith(match["month"].lower()[:3]))
            found = real_date(match["year"], month, match["day"])
            if found:
                yield match.start(), match.end(), found
    for match in YEAR_FIRST.finditer(text):
        found = real_date(match[1], match[3], match[4])
        if found:
            yield match.start(), match.end(), found
    for match in YEAR_LAST.finditer(text):
        # Day first or month first. When both are real and differ (04/05/2027),
        # the text does not say which, so it states neither.
        readings = {real_date(match[4], match[3], match[1]), real_date(match[4], match[1], match[3])} - {None}
        if len(readings) == 1:
            yield match.start(), match.end(), readings.pop()


def quote_spans(page, quote):
    start = page.find(quote)
    while start >= 0:
        yield start, start + len(quote)
        start = page.find(quote, start + 1)


def inside_a_quote(page, quote, found):
    spans = list(quote_spans(page, quote))
    return any(low <= start and end <= high for start, end in found for low, high in spans)


def states_date(page, quote, wanted):
    """page and quote are whitespace-normalised; wanted is a date."""
    return inside_a_quote(page, quote, [(start, end) for start, end, found in dates_in(page) if found == wanted])


def states_year(page, quote, year):
    return inside_a_quote(page, quote, [match.span() for match in ANY_YEAR.finditer(page) if int(match[0]) == year])
