"""v3-date-formats: the same question as support.py (v2), reading more written forms.

Added to v2: a full stop after an ordinal ("November 16th. 2026"), Thai
Buddhist-era years, Thai month names and abbreviations, and Thai digits. Still
refused: a numeric date that reads two ways, a two-digit or missing year, and a
Buddhist-era year left unconverted (2569 never supports the year 2569).

support.py is v2 and stays as it was, so the two can be compared (compare.py).
v3 was written after reading v2's failures on the 18 pages of the M5 report, so
only pages first opened after its freezing commit can test it.
"""
import re

from extraction.support import ANY_YEAR, MONTH, MONTHS, YEAR_FIRST, YEAR_LAST, inside_a_quote, real_date

THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")
THAI_MONTHS = ("มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
               "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม")
THAI_SHORT = ("ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค.")
BUDDHIST_YEARS = range(2500, 2700)  # Buddhist era = Gregorian year + 543

# Between a month and its year. "BE" only in capitals: "be" is an ordinary word.
ERA = r"(?:(?:(?-i:B\.\s?E\.|BE\b)|พ\.\s?ศ\.|พุทธศักราช|ค\.\s?ศ\.)\s*)?"
# The full stop is allowed only after st, nd, rd or th.
DAY = r"(?P<day>\d{1,2})(?:(?:st|nd|rd|th)\.?)?"
YEAR = r"(?P<year>\d{4})(?!\d)"

NAMED = (
    re.compile(rf"(?<!\d){DAY}(?:\s+of\s+|[\s-]+){MONTH},?[\s-]*{ERA}{YEAR}", re.I),
    re.compile(rf"\b{MONTH}\s*(?:the\s+)?{DAY}(?!\d)(?:\s*,\s*|\s+){ERA}{YEAR}", re.I),
)
# Thai is often written without spaces.
THAI = re.compile(rf"(?<!\d)(?P<day>\d{{1,2}})\s*(?P<month>{'|'.join(map(re.escape, THAI_MONTHS + THAI_SHORT))})"
                  rf"\s*{ERA}{YEAR}")

# A Buddhist-era year standing alone says when study is only after one of these.
INTAKE_MARKER = re.compile(
    r"(?:ปีการศึกษา(?:\s*(?:พ\.\s?ศ\.|พุทธศักราช))?|พ\.\s?ศ\.|พุทธศักราช|B\.\s?E\.|\bBE\b)\s*(\d{4})(?!\d)")
# ... and not when it labels a budget year or a yearly round.
NOT_AN_INTAKE = re.compile(r"(?:งบประมาณ|ประจำปี|(?i:fiscal\s+year|financial\s+year|budget\s+year|\bFY))[\s(]*$")


def gregorian(year):
    year = int(year)
    return year - 543 if year in BUDDHIST_YEARS else year


def dates_in(text):
    """(start, end, date) for every full date in text, as a Gregorian date. Digits already ASCII."""
    for pattern in (*NAMED, THAI):
        for match in pattern.finditer(text):
            name = match["month"]
            if pattern is THAI:
                month = (THAI_MONTHS if name in THAI_MONTHS else THAI_SHORT).index(name) + 1
            else:
                month = next(i for i, full in enumerate(MONTHS, 1) if full.startswith(name.lower()[:3]))
            found = real_date(gregorian(match["year"]), month, match["day"])
            if found:
                yield match.start(), match.end(), found
    for match in YEAR_FIRST.finditer(text):
        found = real_date(gregorian(match[1]), match[3], match[4])
        if found:
            yield match.start(), match.end(), found
    for match in YEAR_LAST.finditer(text):
        year = gregorian(match[4])
        # Day first or month first. When both are real and differ, it states neither.
        readings = {real_date(year, match[3], match[1]), real_date(year, match[1], match[3])} - {None}
        if len(readings) == 1:
            yield match.start(), match.end(), readings.pop()


def states_date(page, quote, wanted):
    """page and quote are whitespace-normalised; wanted is a date."""
    page, quote = page.translate(THAI_DIGITS), quote.translate(THAI_DIGITS)
    return inside_a_quote(page, quote, [(start, end) for start, end, found in dates_in(page) if found == wanted])


def states_year(page, quote, year):
    """Does the quote give this Gregorian year, for something that could be an intake?"""
    if year in BUDDHIST_YEARS:
        return False  # an unconverted Thai year
    page, quote = page.translate(THAI_DIGITS), quote.translate(THAI_DIGITS)
    spans = [match.span() for match in ANY_YEAR.finditer(page) if int(match[0]) == year]
    spans += [match.span() for match in INTAKE_MARKER.finditer(page)
              if int(match[1]) - 543 == year and int(match[1]) in BUDDHIST_YEARS
              and not NOT_AN_INTAKE.search(page[:match.start()])]
    return inside_a_quote(page, quote, spans)
