"""Build the one input all extractors receive: title, scheme name and focused page text.

A page of up to MAX_PAGE_CHARS goes in whole. A longer one keeps the lines that
mention what is extracted, plus their neighbours: deadlines and full dates first,
then other date mentions, then funding, then degrees, countries and eligibility.
Kept lines stay in page order.
"""
from dataclasses import dataclass
import hashlib
import re

MAX_PAGE_CHARS = 6000
MAX_LINE_CHARS = 800  # longer lines are split, so one paragraph cannot use the whole budget

MONTH = (r"(?:January|February|March|April|June|July|August|September|October|November|December|"
         r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept|Sep|Oct|Nov|Dec)")
PRIORITIES = (
    # Deadlines and full dates, so that years in news items cannot crowd them out.
    # "May" counts only beside a number: it is also an ordinary verb.
    re.compile(rf"(?i:deadline|closing date|applications? (?:will )?(?:open|clos)|apply by|due by|no later than)|"
               rf"\d(?:st|nd|rd|th)?\s+(?i:{MONTH}|May)\.?,?\s+20\d\d|(?i:{MONTH}|May)\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+20\d\d|"
               r"\b20\d\d-\d\d-\d\d\b"),
    re.compile(rf"(?i:\b{MONTH}\b)|\bMay\s+\d|\d(?:st|nd|rd|th)?\s+May\b|\b20\d\d\b|\b\d{{1,2}}/\d{{1,2}}/\d{{2,4}}\b|"
               r"(?i:\bclos(?:e|es|ed|ing)\b|\bopen(?:s|ed|ing)?\b|\bintake\b|academic year|application period)"),
    re.compile(r"fund|tuition|stipend|allowance|scholarship (?:covers|includes|provides|amount|value)|"
               r"\bfees?\b|waiver|living (?:costs|expenses)|[€£$¥₩฿]|\b(?:EUR|USD|GBP|JPY|KRW|THB|AUD)\b", re.I),
    re.compile(r"master|\bph\.?d\b|doctora|bachelor|undergraduate|postgraduate|\bdegree|eligib|who can apply|"
               r"applicants? (?:must|should)|nationality|citizen|countr|universit|stud(?:y|ies) in", re.I),
)


@dataclass(frozen=True)
class Input:
    title: str
    scheme: str
    page: str  # the focused page text; the only part a quote may come from
    truncated: bool

    @property
    def text(self):
        return f"Scholarship: {self.title}\nScheme: {self.scheme}\n\nPAGE TEXT\n{self.page}"

    @property
    def digest(self):
        return hashlib.sha256(self.text.encode("utf-8", errors="replace")).hexdigest()


def split_long(line):
    """Cut at a sentence end or a space, so every piece can still be quoted from the page."""
    while len(line) > MAX_LINE_CHARS:
        window = line[:MAX_LINE_CHARS + 1]
        cut = window.rfind(". ") + 1 or window.rfind(" ")
        if cut <= 0:
            cut = MAX_LINE_CHARS
        yield line[:cut].strip()
        line = line[cut:].strip()
    if line:
        yield line


def focus(page_text, limit=MAX_PAGE_CHARS):
    """Return (text, truncated)."""
    if len(page_text) <= limit:
        return page_text, False
    lines = [piece for line in page_text.split("\n") for piece in split_long(line)]
    kept, used = set(), 0

    def keep(position):
        nonlocal used
        if position in kept:
            return True
        if 0 <= position < len(lines) and used + len(lines[position]) + 1 <= limit:
            kept.add(position)
            used += len(lines[position]) + 1
            return True
        return False

    for pattern in PRIORITIES:
        for index, line in enumerate(lines):
            # The matching line first; its neighbours are worth nothing without it.
            if pattern.search(line) and keep(index):
                keep(index - 1)
                keep(index + 1)
    if not kept:  # nothing matched: the start of the page is the best guess
        position = 0
        while keep(position):
            position += 1
    return "\n".join(lines[position] for position in sorted(kept)), True


def build_input(title, scheme, page_text):
    page, truncated = focus(page_text)
    return Input(" ".join(title.split()), " ".join(scheme.split()), page, truncated)
