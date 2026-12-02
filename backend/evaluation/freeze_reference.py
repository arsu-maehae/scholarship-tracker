"""Write reference.json: the catalogue values as they stood on 30 November 2026.

  python -m evaluation.freeze_reference      (from backend; needs Git history)

Values, who checked them, the quotes on the review sheets and the owner's spot
check all come from one commit, so later re-checks of the catalogue (which read
newer pages than the extractors saw) cannot move the answers.
"""
import json
from pathlib import Path
import re
import subprocess

from evaluation.score import SCORED

COMMIT = "0f6fb17"
AS_OF = "2026-11-30"
DATA_FILES = ("scholarships", "reviewed_2026-11-18", "reviewed_global_2026-11-18", "scholarships_sprint1")
OUTPUT = Path(__file__).with_name("reference.json")
ROOT = Path(__file__).resolve().parents[2]


def sheet_quotes(sheet):
    """{field: [quotes]} from the "My notes" part of a review sheet."""
    notes = sheet.split("**My notes:**", 1)[-1].split("## How to write values", 1)[0]
    quotes, field = {}, None
    for line in notes.splitlines():
        heading = re.match(r"- `(\w+)`", line)
        if heading:
            field = heading.group(1)
            continue
        quote = re.match(r'\s+- "(.*)" \(https?://', line)
        if quote and field in SCORED:
            quotes.setdefault(field, []).append(quote.group(1))
    return quotes


def spot_check(text):
    """Counts from SPOT_CHECK.md's tables. "Scored" rows are those whose field is scored."""
    counts = {"records": 0, "values": 0, "answered": 0, "wrong": 0, "scored_answered": 0, "scored_wrong": 0}
    for section in re.split(r"^## ", text, flags=re.M)[1:]:
        rows = re.findall(r"^\| \d+ \| ([^|]+) \|[^|]+\|[^|]+\| ([^|]+) \|$", section, flags=re.M)
        answered = False
        for name, answer in rows:
            counts["values"] += 1
            answer = answer.strip().strip("*").lower()
            if answer not in ("yes", "no"):
                continue
            answered = True
            counts["answered"] += 1
            counts["wrong"] += answer == "no"
            if name.strip() in ("Deadline", "Funding"):
                counts["scored_answered"] += 1
                counts["scored_wrong"] += answer == "no"
        counts["records"] += answered
    return counts


def show(path):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", f"{COMMIT}:{path}"]).decode("utf-8-sig")


def build():
    records = {}
    for name in DATA_FILES:
        for record in json.loads(show(f"backend/data/{name}.json"))["scholarships"]:
            if record.get("review_state") != "published":
                continue
            checked_by = record.get("checked_by") or "owner"
            quotes = {}
            if checked_by == "assistant":
                key = record["source_key"].replace(":", "__")
                quotes = sheet_quotes(show(f"docs/review/sprint1/{key}.md").replace("\r\n", "\n"))
            records[record["source_key"]] = {
                "checked_by": checked_by, "last_checked": record.get("last_checked"),
                "values": {field: record.get(field) for field in SCORED}, "quotes": quotes,
            }
    check = spot_check(show("docs/review/sprint1/SPOT_CHECK.md").replace("\r\n", "\n"))
    return {"commit": COMMIT, "as_of": AS_OF, "spot_check": check, "records": dict(sorted(records.items()))}


def main():
    OUTPUT.write_text(json.dumps(build(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT.name} from {COMMIT}")


if __name__ == "__main__":
    main()
