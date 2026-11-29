"""Draft catalogue proposals from stored official-page snapshots. Nothing here publishes."""

# One version for everything that decides what an extractor sees and answers: the
# prompt, the response schema, the input (title and scheme name, then the focused
# page text) and the pattern rules. Change any of them and change this, so cached
# runs are not reused. The prompt is prompts/<version prefix>.txt.
PROMPT_VERSION = "v1-title-scheme"
PROMPT_FILE = "v1.txt"

EXTRACTORS = ("pattern", "gemini", "ollama")

# The only fields that are extracted, and the ones the evaluation will score.
FIELDS = (
    "application_opens", "application_deadline", "deadline_note", "funding_category",
    "degree_levels", "countries", "intake_year", "call_status",
)
