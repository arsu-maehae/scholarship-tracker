"""The non-AI baseline: conservative rules over the same input the models get.

The date expressions and the idea of refusing ambiguous deadlines come from the
restart worktree's extraction.py; the rules for the other fields are new. Every
rule proposes nothing when the page is unclear or disagrees with itself. The
rules were written from test fixtures, not tuned on the real snapshots.

The title and scheme name in the input are ignored: a rule cannot use them to
tell programmes apart, and they are not page text that could be quoted.
"""
from datetime import date
import re

MONTH_NAMES = ("january", "february", "march", "april", "may", "june", "july", "august",
               "september", "october", "november", "december")
MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
         r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
DAY = r"\d{1,2}(?:st|nd|rd|th)?"
DATE = re.compile(
    rf"\b(?:(?P<d1>{DAY})\s+(?P<m1>{MONTH})\.?,?\s+(?P<y1>\d{{4}})|"
    rf"(?P<m2>{MONTH})\.?\s+(?P<d2>{DAY}),?\s+(?P<y2>\d{{4}})|"
    r"(?P<iso>\d{4}-\d{2}-\d{2}))\b", re.I)
OTHER_DATE = re.compile(rf"(?i:\b(?:{MONTH.replace('|May|', '|')})\b)|\bMay\s+\d|\d\s+May\b|"
                        r"\b\d{1,2}[/.]\d{1,2}[/.]\d{2,4}\b")

DEADLINE = re.compile(r"\b(?:deadlines?|closing date|applications? (?:will )?clos(?:e|es|ed|ing)|"
                      r"apply by|submit(?:ted)? by|due by|no later than)\b", re.I)
OPENING = re.compile(r"\b(?:applications? (?:will )?open(?:s|ed|ing)?|opening date|apply from|"
                     r"application (?:period|window) (?:starts|begins|opens))\b", re.I)
HEDGE = re.compile(r"\b(?:or|between|depending|alternatively|extensions?|extended|estimated|tentative|"
                   r"expected|usually|typically|previous|last year|to be (?:announced|confirmed))\b", re.I)
TIME = re.compile(r"\b\d{1,2}[:.]\d{2}\s*(?:[ap]\.?m\.?\b)?|\b\d{1,2}\s*[ap]\.?m\.?\b|\bmidnight\b|\bnoon\b|"
                  r"\b(?:GMT|UTC|BST|CET|CEST|EET|JST|KST|ICT|AEST|AEDT)\b|\btime ?zone\b|\blocal time\b|"
                  r"(?-i:\b[A-Z][A-Za-z]+ time\b)", re.I)  # "Helsinki time", not "full time"

NEGATED = re.compile(r"\b(?:not|no|never|neither|cannot|isn't|aren't)\b", re.I)
CONDITIONAL = re.compile(r"\b(?:if|when|once|after|until|unless|whether|before)\b", re.I)

FUNDING_RULES = {
    "full": re.compile(r"\bfully[- ]funded\b|\bfull(?:y)? (?:scholarship|funding)\b|\bfull[- ]ride\b", re.I),
    "tuition_only": re.compile(r"\btuition(?: fees?)?[- ]only\b|\bonly (?:covers? )?(?:the )?tuition\b|"
                               r"\bcovers? (?:the )?tuition(?: fees)? only\b", re.I),
    "partial": re.compile(r"\bpartial(?:ly)? (?:scholarship|funding|funded|tuition|award|support)\b", re.I),
}

# "bachelor's degree" alone is usually an entry requirement, so a level needs a
# word showing it is what the award pays for.
STUDY = r"(?:programmes?|programs?|courses?|studies|study|scholarships?|students|candidates)"
DEGREE_RULES = {
    "bachelor": re.compile(rf"\b(?:bachelor(?:'s|’s|s)?|undergraduate)(?: degree)? {STUDY}\b", re.I),
    "master": re.compile(rf"\b(?:master(?:'s|’s|s)?|MSc)(?: degree)? {STUDY}\b|\bMSc in\b", re.I),
    "phd": re.compile(rf"\b(?:Ph\.?D\.?|doctoral)(?: degree)? {STUDY}\b", re.I),
    "master_phd": re.compile(r"\bintegrated (?:master(?:'s|’s)?|MSc?)\W{1,3}(?:and |leading to )?(?:Ph\.?D|doctora)", re.I),
}

COUNTRIES = {
    # "us" is safe here: a name only counts straight after "study in", "universities in" and the like.
    "united kingdom": "GB", "uk": "GB", "united states": "US", "usa": "US", "us": "US", "japan": "JP", "germany": "DE",
    "south korea": "KR", "republic of korea": "KR", "korea": "KR", "netherlands": "NL", "australia": "AU",
    "finland": "FI", "sweden": "SE", "italy": "IT", "spain": "ES", "slovenia": "SI", "france": "FR",
    "belgium": "BE", "austria": "AT", "denmark": "DK", "norway": "NO", "switzerland": "CH", "ireland": "IE",
    "portugal": "PT", "poland": "PL", "estonia": "EE", "china": "CN", "singapore": "SG", "thailand": "TH",
    "canada": "CA", "new zealand": "NZ", "taiwan": "TW", "hong kong": "HK",
}
COUNTRY = "|".join(sorted(COUNTRIES, key=len, reverse=True))
# Study destination only: "applicants from Thailand" is nationality and does not match.
DESTINATION = re.compile(
    rf"\b(?:stud(?:y|ies|ying)|universit(?:y|ies)|courses?|programmes?|programs?|degree) (?:\w+ )?(?:in|at universities in) "
    rf"(?:the )?(?P<list>(?:{COUNTRY})(?:(?:,\s*|\s+and\s+|\s+or\s+)(?:the )?(?:{COUNTRY}))*)\b", re.I)

INTAKE = re.compile(
    r"\b(?:(?P<a>20\d\d) intake|intake (?:of |in |for )?(?:\w+ )?(?P<b>20\d\d)|"
    r"(?:start|starts|starting|begin|begins|beginning) (?:their studies )?in (?:\w+ )?(?P<c>20\d\d)|"
    r"academic year (?P<d>20\d\d)\s*[-/–]\s*(?:20)?\d\d)\b", re.I)

CALL_RULES = {
    "upcoming": re.compile(r"\bapplications? (?:will open|(?:are |is )?not yet open|(?:are |is )?opening soon)\b", re.I),
    "open": re.compile(r"\bapplications? (?:are|is) (?:now |currently )?open\b", re.I),
    "closed": re.compile(r"\bapplications? (?:(?:are|is) (?:now |currently )?closed|(?:have|has) (?:now )?closed)\b", re.I),
}


def parse(match):
    try:
        if match["iso"]:
            return date.fromisoformat(match["iso"])
        day, month, year = ((match["d1"], match["m1"], match["y1"]) if match["d1"]
                            else (match["d2"], match["m2"], match["y2"]))
        number = next(i for i, name in enumerate(MONTH_NAMES, 1) if name.startswith(month.lower()[:3]))
        return date(int(year), number, int(re.match(r"\d+", day)[0]))
    except ValueError:
        return None


def dated_passages(lines, trigger):
    """Lines that name the event, joined with the next line when they are only a heading."""
    for index, line in enumerate(lines):
        if not trigger.search(line):
            continue
        if DATE.search(line) or OTHER_DATE.search(line):
            yield line
        elif len(line) <= 80 and index + 1 < len(lines) and DATE.search(lines[index + 1]):
            yield f"{line}\n{lines[index + 1]}"


def single_date(lines, trigger):
    """(date, passage) only when every dated passage gives the same single clear date."""
    found = {}
    for passage in dated_passages(lines, trigger):
        matches = list(DATE.finditer(passage))
        rest = DATE.sub(" ", passage)
        if len(matches) != 1 or parse(matches[0]) is None or OTHER_DATE.search(rest) or HEDGE.search(rest):
            return None  # one unclear mention is enough to say nothing
        found.setdefault(parse(matches[0]), passage)
    if len(found) != 1:
        return None
    return next(iter(found.items()))


def only_value(lines, rules, skip):
    """(value, line) when exactly one rule matches anywhere on the page."""
    found = {}
    for line in lines:
        if skip.search(line):
            continue
        for value, rule in rules.items():
            if rule.search(line):
                found.setdefault(value, line)
    return next(iter(found.items())) if len(found) == 1 else None


def listed_values(per_line):
    """(sorted values, line) when one line names every value found, so one quote supports all."""
    everything = set().union(*(values for values, _ in per_line)) if per_line else set()
    for values, line in per_line:
        if everything and values == everything:
            return sorted(everything), line
    return None


def extract(source):
    """source is an inputs.Input. Return {field: {value, quote}}."""
    lines = [line.strip() for line in source.page.split("\n") if line.strip()]
    answer = {}

    def propose(field, value, quote):
        answer[field] = {"value": value, "quote": quote}

    deadline = single_date(lines, DEADLINE)
    if deadline:
        propose("application_deadline", deadline[0].isoformat(), deadline[1])
        if TIME.search(DATE.sub(" ", deadline[1])):
            propose("deadline_note", " ".join(deadline[1].split())[:2000], deadline[1])
    opens = single_date(lines, OPENING)
    if opens:
        propose("application_opens", opens[0].isoformat(), opens[1])

    funding = only_value(lines, FUNDING_RULES, NEGATED)
    if funding:
        propose("funding_category", *funding)

    degrees = listed_values([
        (values, line) for line in lines
        if (values := {level for level, rule in DEGREE_RULES.items() if rule.search(line)})])
    if degrees:
        propose("degree_levels", *degrees)

    countries = listed_values([
        (values, line) for line in lines
        if not NEGATED.search(line) and (values := {
            COUNTRIES[name.lower()] for match in DESTINATION.finditer(line)
            for name in re.findall(rf"\b(?:{COUNTRY})\b", match["list"], re.I)})])
    if countries:
        propose("countries", *countries)

    years = {}
    for line in lines:
        for match in INTAKE.finditer(line):
            years.setdefault(int(match["a"] or match["b"] or match["c"] or match["d"]), line)
    if len(years) == 1:
        propose("intake_year", *next(iter(years.items())))

    status = only_value(lines, CALL_RULES, CONDITIONAL)
    if status:
        propose("call_status", *status)
    return answer
