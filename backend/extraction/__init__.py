"""Draft catalogue proposals from stored official-page snapshots. Nothing here publishes."""

# One version for everything that decides what an extractor sees and what is kept
# of its answer: the prompt, the response schema, the input (title and scheme
# name, then the focused page text), the pattern rules and the guardrails. Change
# any of them and change this, so cached runs are not reused.
#   v1-title-scheme   first real run, 29 November 2026
#   v2-date-support   same prompt, input and rules; dates and intake_year must be
#                     stated in their quote (added after seeing the v1 results)
#   v3-date-formats   same prompt, input and rules; the date check also reads
#                     "16th.", Thai months and digits and Buddhist-era years
#                     (written after the M5 report; see docs/EXTRACTION.md)
PROMPT_VERSION = "v3-date-formats"
PROMPT_FILE = "v1.txt"  # unchanged since v1

EXTRACTORS = ("pattern", "gemini", "ollama")

# The only fields that are extracted, and the ones the evaluation will score.
FIELDS = (
    "application_opens", "application_deadline", "deadline_note", "funding_category",
    "degree_levels", "countries", "intake_year", "call_status",
)
