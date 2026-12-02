"""Offline tests for extraction: input, guardrails, pattern rules, providers, runs and review.

Uses a disposable SQLite database and fake Gemini and Ollama replies: no network,
no model and no PostgreSQL. All records and pages are fictional.

Run from backend: python -m unittest discover -s tests -p "test_extraction*.py" -v
"""
from contextlib import redirect_stdout
from datetime import date, datetime, timezone
from email.message import Message
import io
import json
from pathlib import Path
import socket
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request

from sqlalchemy import JSON, create_engine, select
from sqlalchemy.orm import Session

from extraction import FIELDS, PROMPT_VERSION, pattern, providers
from extraction import run as extraction_run
from extraction.checks import IdentityError, check_proposals
from extraction.inputs import MAX_PAGE_CHARS, build_input, focus
from extraction.providers import (
    NOT_CONFIGURED, ConfigError, Gemini, Ollama, ProviderError, Reply, gemini_from_env, ollama_from_env,
)
from extraction.review import review
from extraction.run import Pattern, RunError, main, run
from models import Base, CatalogueSource, ExtractionRun, Scholarship, ScholarshipScheme, SourceSnapshot
from pipeline.text import content_hash, visible_text

FIXTURES = Path(__file__).parent / "fixtures"
PAGE = visible_text((FIXTURES / "extraction_page.html").read_bytes())
HOSTILE = visible_text((FIXTURES / "injection_page.html").read_bytes())
IDENTITY = {"source_key": "test:award", "scheme_slug": "test", "title": "Example Study Award", "cycle": "2030"}
DEADLINE_LINE = "Application deadline: 15 January 2030 at 23:59 Helsinki time."


def source_input(page=PAGE):
    return build_input("Example Study Award", "Test scheme", page)


def proposal(value, quote):
    return {"value": value, "quote": quote}


def check(answer, page=PAGE):
    return check_proposals(answer, page, IDENTITY)


def setUpModule():
    """Any test that tries to open a connection fails."""
    def no_network(*_, **__):
        raise AssertionError("A test tried to open a real connection")

    for target in ("create_connection", "getaddrinfo"):
        patcher = patch.object(socket, target, no_network)
        patcher.start()
        unittest.addModuleCleanup(patcher.stop)


class InputTests(unittest.TestCase):
    def test_a_short_page_goes_in_whole_with_title_and_scheme(self):
        result = source_input()
        self.assertEqual((result.page, result.truncated), (PAGE, False))
        self.assertEqual(result.text, f"Scholarship: Example Study Award\nScheme: Test scheme\n\nPAGE TEXT\n{PAGE}")

    def test_title_or_scheme_changes_the_digest(self):
        self.assertNotEqual(source_input().digest, build_input("Other", "Test scheme", PAGE).digest)
        self.assertNotEqual(source_input().digest, build_input("Example Study Award", "Other", PAGE).digest)

    def test_a_long_page_keeps_dates_first_then_funding_then_eligibility_in_page_order(self):
        filler = [f"Campus life paragraph number {n} about clubs and cafes." for n in range(400)]
        lines = (["Eligibility: open to all nationalities."] + filler[:200]
                 + ["The monthly stipend is EUR 900."] + filler[200:]
                 + ["Heading before", "Application deadline: 3 March 2030", "Line after"])
        text, truncated = focus("\n".join(lines))
        self.assertTrue(truncated)
        self.assertLessEqual(len(text), MAX_PAGE_CHARS)
        kept = text.split("\n")
        for line in ("Heading before", "Application deadline: 3 March 2030", "Line after",
                     "The monthly stipend is EUR 900.", "Eligibility: open to all nationalities."):
            self.assertIn(line, kept)
        self.assertEqual(kept, sorted(kept, key=lines.index))
        # With room for only one tier, the date wins over funding and eligibility.
        small, _ = focus("\n".join(lines), limit=80)
        self.assertIn("Application deadline: 3 March 2030", small)
        self.assertNotIn("stipend", small)

    def test_a_full_date_is_not_crowded_out_by_lines_that_only_name_a_year(self):
        news = [f"News item {n}: our alumni met in 2029." for n in range(400)]
        text, _ = focus("\n".join(news + ["Send your forms before 3 March 2030."]))
        self.assertIn("3 March 2030", text)

    def test_a_very_long_line_is_split_and_can_still_be_quoted(self):
        page = "Intro words. " * 700 + "The application deadline is 3 March 2030. " + "More words. " * 700
        text, truncated = focus(page)
        self.assertTrue(truncated)
        self.assertIn("3 March 2030", text)
        for line in text.split("\n"):
            self.assertIn(line, " ".join(page.split()))

    def test_a_long_page_with_no_matching_line_keeps_the_start(self):
        text, truncated = focus("\n".join(f"zzz {n}" for n in range(2000)))
        self.assertTrue(truncated)
        self.assertTrue(text.startswith("zzz 0\nzzz 1"))


class CheckTests(unittest.TestCase):
    def test_found_quote_is_accepted_with_whitespace_differences(self):
        proposed, rejected = check({"application_deadline": proposal(
            "2030-01-15", "  Application   deadline:\n15 January\t2030 ")})
        self.assertEqual(proposed["application_deadline"]["value"], "2030-01-15")
        self.assertEqual(rejected, {})

    def test_missing_or_invented_quote_is_rejected(self):
        for quote, reason in [("Deadline is 1 June 2030", "not in the snapshot"),
                              ("APPLICATION DEADLINE: 15 JANUARY 2030", "not in the snapshot"),
                              (None, "no evidence quote"), ("", "no evidence quote"), ("on", "no evidence quote")]:
            with self.subTest(quote=quote):
                proposed, rejected = check({"application_deadline": proposal("2030-01-15", quote)})
                self.assertEqual(proposed, {})
                self.assertEqual(rejected["application_deadline"]["check"], "quote")
                self.assertIn(reason, rejected["application_deadline"]["reason"])

    def test_the_title_in_the_input_is_not_evidence(self):
        proposed, rejected = check({"call_status": proposal("open", "Scheme: Test scheme")})
        self.assertEqual(proposed, {})
        self.assertEqual(rejected["call_status"]["check"], "quote")

    def test_the_importer_validation_rejects_bad_values(self):
        bad = {"application_deadline": "15 January 2030", "application_opens": "2030-02-30",
               "funding_category": "generous", "degree_levels": ["diploma"], "countries": ["Finland"],
               "intake_year": "2030", "call_status": True, "deadline_note": "x" * 2001}
        proposed, rejected = check({name: proposal(value, DEADLINE_LINE) for name, value in bad.items()})
        self.assertEqual(proposed, {})
        self.assertEqual({name: item["check"] for name, item in rejected.items()}, dict.fromkeys(FIELDS, "value"))

    def test_one_bad_value_does_not_reject_the_others(self):
        proposed, rejected = check({"countries": proposal(["SE", "FI"], "in Finland and Sweden"),
                                    "intake_year": proposal(1, "2030 intake")})
        self.assertEqual(proposed["countries"]["value"], ["FI", "SE"])
        self.assertEqual(list(rejected), ["intake_year"])

    def test_opening_after_deadline_rejects_both_dates(self):
        opens, closes = "Opens 1 February 2030.", "Closes 15 January 2030."
        proposed, rejected = check({"application_opens": proposal("2030-02-01", opens),
                                    "application_deadline": proposal("2030-01-15", closes)},
                                   page=f"{opens}\n{closes}")
        self.assertEqual(proposed, {})
        self.assertEqual({name: item["reason"] for name, item in rejected.items()}, dict.fromkeys(
            ("application_opens", "application_deadline"), "application_opens is later than application_deadline"))

    def test_empty_answers_are_neither_proposed_nor_rejected(self):
        answer = {"funding_category": proposal("unknown", DEADLINE_LINE), "call_status": proposal("unknown", ""),
                  "degree_levels": proposal([], DEADLINE_LINE), "countries": proposal(None, None),
                  "deadline_note": proposal("  ", DEADLINE_LINE), "intake_year": None, "application_opens": {}}
        self.assertEqual(check(answer), ({}, {}))

    def test_identity_and_other_fields_cannot_be_set(self):
        identity = dict(IDENTITY)
        answer = {name: proposal("changed", DEADLINE_LINE)
                  for name in ("source_key", "scheme_slug", "title", "cycle", "review_state", "last_checked")}
        proposed, rejected = check_proposals(answer, PAGE, identity)
        self.assertEqual(proposed, {})
        self.assertEqual({item["check"] for item in rejected.values()}, {"field"})
        self.assertEqual(identity, IDENTITY)

    def test_stored_output_is_safe_for_jsonb(self):
        proposed, rejected = check({"deadline_note": proposal("a\x00\ud800" + "b" * 5000, "nowhere\x00"),
                                    "x\x00y": [[[[["deep"]]]]]})
        text = json.dumps([proposed, rejected], ensure_ascii=False)
        text.encode("utf-8")
        self.assertNotIn("\\u0000", text)
        self.assertLessEqual(len(rejected["deadline_note"]["value"]), 2000)

    def test_a_quoted_value_with_unstorable_characters_is_rejected(self):
        proposed, rejected = check({"deadline_note": proposal("a\x00b", DEADLINE_LINE),
                                    "countries": proposal(["F\x00"], DEADLINE_LINE)})
        self.assertEqual(proposed, {})
        self.assertNotIn("\\u0000", json.dumps(rejected))
        self.assertEqual({item["check"] for item in rejected.values()}, {"value"})

    def test_a_record_the_importer_would_refuse_is_reported(self):
        with self.assertRaises(IdentityError):
            check_proposals({}, PAGE, IDENTITY | {"source_key": "Not Valid"})


class DateSupportTests(unittest.TestCase):
    """The quote must state the date or year proposed from it (since v2; v3 reads more forms)."""

    def date_result(self, quote, value="2030-03-03", page=None, field="application_deadline"):
        proposed, rejected = check({field: proposal(value, quote)}, page=quote if page is None else page)
        if field in proposed:
            return "accepted"
        self.assertEqual((rejected[field]["check"], rejected[field]["value"], rejected[field]["quote"]),
                         ("support", value, quote))
        return rejected[field]["reason"]

    def test_a_date_stated_in_full_is_accepted(self):
        for field in ("application_opens", "application_deadline"):
            with self.subTest(field=field):
                self.assertEqual(self.date_result("Deadline: 3 March 2030 at noon.", field=field), "accepted")

    def test_different_written_formats_are_accepted(self):
        for text in ("3 March 2030", "03 March 2030", "3rd March 2030", "3rd of March, 2030", "3 Mar 2030",
                     "3 Mar. 2030", "03-Mar-2030", "3 MARCH 2030", "March 3, 2030", "March 3rd 2030",
                     "Mar. 3, 2030", "March the 3rd, 2030", "2030-03-03", "2030/03/03", "2030.3.3",
                     "03/03/2030", "3.3.2030", "03-03-2030", "3 March\n2030",
                     "from 1 February 2030 to 3 March 2030", "01.02.2030-03.03.2030"):
            with self.subTest(text=text):
                self.assertEqual(self.date_result(f"Apply by {text}."), "accepted")
        # Day first and month first are both fine when only one reading is a date.
        for text in ("31/03/2030", "03/31/2030"):
            with self.subTest(text=text):
                self.assertEqual(self.date_result(text, value="2030-03-31"), "accepted")

    def test_day_and_month_without_a_year_is_rejected(self):
        for quote in ("Apply by 3 March.", "Apply by March 3.", "Applications are possible from 3 March.",
                      "3 March - 30 April", "03/03", "03/03/30"):
            with self.subTest(quote=quote):
                self.assertEqual(self.date_result(quote), "quote does not state this date")

    def test_a_month_or_month_range_is_rejected(self):
        for value in ("2030-02-01", "2030-02-28", "2030-03-31"):
            for quote in ("Application Period : February - March", "February - March 2030",
                          "February 2030 - March 2030", "Studies start in March 2030."):
                with self.subTest(value=value, quote=quote):
                    self.assertEqual(self.date_result(quote, value=value), "quote does not state this date")

    def test_a_year_alone_is_not_a_date(self):
        for quote in ("The 2030 call is open.", "Academic years 2030-32", "N/A for 2030"):
            for value in ("2030-01-01", "2030-12-31"):
                with self.subTest(quote=quote, value=value):
                    self.assertEqual(self.date_result(quote, value=value), "quote does not state this date")

    def test_a_different_date_is_rejected(self):
        for quote in ("13 March 2030", "30 March 2030", "3 April 2030", "3 March 2031", "March 30, 2030",
                      "2030-03-30", "3 March and later, 2030"):
            with self.subTest(quote=quote):
                self.assertEqual(self.date_result(quote), "quote does not state this date")

    def test_a_numeric_date_that_reads_two_ways_is_rejected(self):
        for value in ("2030-04-05", "2030-05-04"):
            with self.subTest(value=value):
                self.assertEqual(self.date_result("Deadline 04/05/2030", value=value),
                                 "quote does not state this date")

    def test_a_quote_cut_out_of_a_longer_number_states_nothing(self):
        page = "Deadline: 13 March 2030."
        self.assertEqual(self.date_result("3 March 2030", page=page), "quote does not state this date")
        # The same words elsewhere on the page, whole, do count.
        self.assertEqual(self.date_result("3 March 2030", page=page + " Interviews: 3 March 2030."), "accepted")

    def test_the_date_must_be_in_the_quote_not_just_on_the_page(self):
        self.assertEqual(self.date_result("Apply early.", page="Apply early. Deadline 3 March 2030."),
                         "quote does not state this date")

    def test_intake_year_must_appear_in_its_quote(self):
        for quote in ("The 2030 intake.", "Academic years 2030-32", "Start on 1 October 2030."):
            with self.subTest(quote=quote):
                proposed, _ = check({"intake_year": proposal(2030, quote)}, page=quote)
                self.assertEqual(proposed["intake_year"]["value"], 2030)
        for quote in ("Programs in the following academic year", "The 2029 intake.", "Reference 120301",
                      "Academic year 2029-30"):
            with self.subTest(quote=quote):
                proposed, rejected = check({"intake_year": proposal(2030, quote)}, page=quote)
                self.assertEqual(proposed, {})
                self.assertEqual((rejected["intake_year"]["check"], rejected["intake_year"]["reason"]),
                                 ("support", "quote does not state this year"))

    def test_an_unsupported_date_does_not_take_a_supported_one_with_it(self):
        page = "Applications open in September. Deadline: 15 January 2030."
        proposed, rejected = check({
            "application_opens": proposal("2030-09-01", "Applications open in September."),
            "application_deadline": proposal("2030-01-15", "Deadline: 15 January 2030.")}, page=page)
        self.assertEqual((list(proposed), list(rejected)), (["application_deadline"], ["application_opens"]))

    def test_other_fields_are_not_held_to_this_rule(self):
        proposed, rejected = check({"call_status": proposal("closed", "The 2018 programme"),
                                    "deadline_note": proposal("By 3 March 2030", "See the website")},
                                   page="The 2018 programme. See the website.")
        self.assertEqual((set(proposed), rejected), ({"call_status", "deadline_note"}, {}))


class PatternTests(unittest.TestCase):
    def values(self, *lines):
        return {name: item["value"] for name, item in pattern.extract(source_input("\n".join(lines))).items()}

    def test_the_fixture_page(self):
        answer = pattern.extract(source_input())
        self.assertEqual({name: item["value"] for name, item in answer.items()}, {
            "application_opens": "2029-09-01", "application_deadline": "2030-01-15",
            "deadline_note": DEADLINE_LINE, "funding_category": "full", "degree_levels": ["master", "phd"],
            "countries": ["FI", "SE"], "intake_year": 2030, "call_status": "open"})
        proposed, rejected = check(answer)
        self.assertEqual((set(proposed), rejected), (set(FIELDS), {}))

    def test_a_heading_followed_by_a_date_is_read_together(self):
        answer = pattern.extract(source_input("Application deadline\n15th January 2030\nOther text"))
        self.assertEqual(answer["application_deadline"],
                         proposal("2030-01-15", "Application deadline\n15th January 2030"))

    def test_a_note_needs_a_time_or_time_zone(self):
        self.assertNotIn("deadline_note", self.values("Deadline for full time study: 15 January 2030"))
        self.assertIn("deadline_note", self.values("Deadline: 15 January 2030, 5pm UK time"))
        self.assertEqual(self.values("Study in the US with this award.")["countries"], ["US"])

    def test_date_forms(self):
        for text in ("Deadline: 2030-01-15", "Apply by January 15, 2030", "Closing date: 15 Jan 2030"):
            with self.subTest(text=text):
                self.assertEqual(self.values(text)["application_deadline"], "2030-01-15")

    def test_unclear_or_competing_dates_give_nothing(self):
        for lines in (["Deadline 12 January 2030", "Deadline 15 January 2031"],
                      ["Deadline 12 January 2030 or 15 February"],
                      ["Deadline expected to be 15 January 2030"],
                      ["Deadline: 15 January 2030 or 02/03/2030"],
                      ["Deadline: 29 February 2030"],
                      ["Deadline: 15 January"],
                      ["Deadline: 15 January 2030", "Round two deadline: March"]):
            with self.subTest(lines=lines):
                self.assertEqual(self.values(*lines), {})

    def test_requirements_nationality_and_conditions_are_not_read_as_facts(self):
        self.assertEqual(self.values(
            "Applicants must hold a bachelor's degree.",
            "Open to applicants from Thailand.",
            "This award is not fully funded.",
            "Once applications are closed, we review them.",
            "Fiscal year 2030.",
        ), {})

    def test_disagreeing_funding_or_status_gives_nothing(self):
        self.assertEqual(self.values("A fully funded place.", "A partial scholarship.",
                                     "Applications are open.", "Applications have closed."), {})

    def test_levels_on_separate_lines_have_no_single_quote_so_nothing_is_proposed(self):
        self.assertEqual(self.values("Our master's programmes.", "Our PhD studies."), {})

    def test_the_title_and_scheme_are_ignored(self):
        title = build_input("Fully funded master's programmes, deadline 1 May 2030", "Study in Japan", "Nothing here.")
        self.assertEqual(pattern.extract(title), {})


def http_error(code):
    return HTTPError("https://example.invalid", code, "error", Message(), io.BytesIO(b"secret body"))


class FakeTransport:
    """Returns the queued answers; records what would have been sent."""

    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []

    def __call__(self, request, timeout, local=False):
        self.requests.append((request, timeout, local))
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer if isinstance(answer, bytes) else json.dumps(answer).encode()


ANSWER = {"application_deadline": proposal("2030-01-15", "Application deadline: 15 January 2030")}


def gemini_reply(text=None, finish="STOP"):
    return {"candidates": [{"finishReason": finish, "content": {"parts": [
        {"text": json.dumps(ANSWER) if text is None else text}]}}],
            "usageMetadata": {"promptTokenCount": 120, "candidatesTokenCount": 30}}


def ollama_reply(text=None, done="stop"):
    return {"message": {"content": json.dumps(ANSWER) if text is None else text}, "done_reason": done,
            "prompt_eval_count": 200, "eval_count": 40}


TAGS = {"models": [{"name": "gemma4:e4b"}, {"name": "gemma4:e2b"}]}


class GeminiTests(unittest.TestCase):
    KEY = "test-key-123"

    def provider(self, *answers):
        self.transport = FakeTransport(*answers)
        return Gemini(self.KEY, transport=self.transport)

    def test_success_sends_schema_temperature_zero_and_key_only_in_a_header(self):
        reply = self.provider(gemini_reply()).extract(source_input())
        self.assertEqual(reply, Reply(ANSWER, 120, 30))
        request, timeout, local = self.transport.requests[0]
        self.assertEqual((timeout, local), (60, False))
        self.assertTrue(request.full_url.endswith("gemini-3.5-flash-lite:generateContent"))
        self.assertNotIn(self.KEY, request.full_url)
        self.assertNotIn(self.KEY.encode(), request.data)
        self.assertEqual(request.get_header("X-goog-api-key"), self.KEY)
        body = json.loads(request.data)
        self.assertEqual(body["generationConfig"]["temperature"], 0)
        self.assertEqual(body["generationConfig"]["responseJsonSchema"], providers.SCHEMA)
        self.assertEqual(body["contents"][0]["parts"][0]["text"], source_input().text)
        self.assertEqual(body["systemInstruction"]["parts"][0]["text"], providers.prompt())

    def test_failures_become_provider_errors(self):
        cases = [
            (http_error(429), "429", True), (http_error(403), "HTTP 403", True),
            (http_error(503), "HTTP 503", False), (TimeoutError(), "timed out", False),
            (URLError(TimeoutError()), "timed out", False), (URLError(OSError("x")), "could not be reached", False),
            (ConnectionResetError(), "connection failed", False), (b"<html>", "did not answer with JSON", False),
            (gemini_reply("not json"), "not a JSON object", False), (gemini_reply("[1]"), "not a JSON object", False),
            (gemini_reply('{"intake_year": NaN}'), "not a JSON object", False),
            (gemini_reply(finish="MAX_TOKENS"), "incomplete", False), ({"candidates": []}, "no answer", False),
        ]
        for answer, message, fatal in cases:
            with self.subTest(message=message):
                with self.assertRaises(ProviderError) as caught:
                    self.provider(answer).extract(source_input())
                self.assertIn(message, str(caught.exception))
                self.assertEqual(caught.exception.fatal, fatal)
                for secret in (self.KEY, "secret body"):
                    self.assertNotIn(secret, str(caught.exception))
                self.assertEqual(len(self.transport.requests), 1)  # never retried

    def test_only_runs_with_a_key_and_the_free_tier_confirmation(self):
        for env in ({}, {"GEMINI_API_KEY": "k"}, {"GEMINI_FREE_TIER_CONFIRMED": "true"},
                    {"GEMINI_API_KEY": "k", "GEMINI_FREE_TIER_CONFIRMED": "yes"},
                    {"GEMINI_API_KEY": "  ", "GEMINI_FREE_TIER_CONFIRMED": "true"}):
            with self.subTest(env=env):
                self.assertIsNone(gemini_from_env(env))
        configured = gemini_from_env({"GEMINI_API_KEY": "k", "GEMINI_FREE_TIER_CONFIRMED": "TRUE",
                                      "GEMINI_MODEL": "some-flash-lite"})
        self.assertEqual(configured.model, "some-flash-lite")

    def test_the_command_skips_unconfigured_gemini_without_touching_anything(self):
        class Console(io.StringIO):
            def reconfigure(self, **_):
                pass

        output = Console()
        # No real database module and no .env: the engine must not even be used.
        with patch.dict(sys.modules, {"database": SimpleNamespace(engine=None)}),                 patch.dict("os.environ", {"GEMINI_API_KEY": "", "GEMINI_FREE_TIER_CONFIRMED": ""}),                 patch.object(extraction_run, "run", side_effect=AssertionError("must not run")),                 redirect_stdout(output):
            self.assertEqual(main(["--extractor", "gemini"]), 0)
        self.assertEqual(output.getvalue().strip(), NOT_CONFIGURED)
        self.assertIn("Gemini not configured, skipped", NOT_CONFIGURED)

    def test_bad_settings_are_refused_without_printing_the_key(self):
        with self.assertRaises(ConfigError):
            Gemini("k", model="../other")
        with self.assertRaises(ConfigError) as caught:
            Gemini("secret\nkey")
        self.assertNotIn("secret", str(caught.exception))

    def test_redirects_are_not_followed(self):
        handler = providers._NoRedirects()
        self.assertIsNone(handler.redirect_request(Request("https://a.invalid"), None, 302, "", {}, "https://b.invalid"))


class OllamaTests(unittest.TestCase):
    def provider(self, *answers, **settings):
        self.transport = FakeTransport(*answers)
        return Ollama(transport=self.transport, **settings)

    def test_success(self):
        provider = self.provider(ollama_reply())
        self.assertEqual(provider.extract(source_input()), Reply(ANSWER, 200, 40))
        request, timeout, local = self.transport.requests[0]
        self.assertEqual((request.full_url, timeout, local), ("http://localhost:11434/api/chat", 300, True))
        body = json.loads(request.data)
        self.assertEqual((body["format"], body["options"]["temperature"], body["stream"], body["think"]),
                         (providers.SCHEMA, 0, False, False))
        self.assertEqual(body["messages"][1], {"role": "user", "content": source_input().text})

    def test_missing_fields_are_simply_not_proposed(self):
        reply = self.provider(ollama_reply("{}")).extract(source_input())
        self.assertEqual(check(reply.answer), ({}, {}))

    def test_failures_become_provider_errors(self):
        for answer, message in [(ollama_reply("{broken"), "not a JSON object"), (TimeoutError(), "timed out"),
                                (ollama_reply(done="length"), "cut off"), ({"done": True}, "not a JSON object"),
                                (http_error(429), "429"), (http_error(500), "HTTP 500")]:
            with self.subTest(message=message), self.assertRaisesRegex(ProviderError, message):
                self.provider(answer).extract(source_input())

    def test_model_selection(self):
        self.assertIsNone(self.provider(TAGS).select_model())
        fallback = self.provider({"models": [{"name": "gemma4:e2b"}]})
        self.assertIn("using gemma4:e2b", fallback.select_model())
        self.assertEqual(fallback.model, "gemma4:e2b")
        with self.assertRaisesRegex(ConfigError, "Neither"):
            self.provider({"models": []}).select_model()
        with self.assertRaisesRegex(ConfigError, "Ollama is not running"):
            self.provider(URLError(ConnectionRefusedError())).select_model()

    def test_only_a_local_host_is_allowed(self):
        for host in ("http://ollama.example.com:11434", "https://localhost:11434", "http://10.0.0.5:11434"):
            with self.subTest(host=host), self.assertRaises(ConfigError):
                ollama_from_env({"OLLAMA_HOST": host})
        self.assertEqual(ollama_from_env({"OLLAMA_HOST": "http://127.0.0.1:11434/"}).host, "http://127.0.0.1:11434")


class Fake:
    """An extractor whose replies the test chooses."""
    extractor, model = "ollama", "fake-model"

    def __init__(self, *replies):
        self.replies, self.inputs = list(replies), []

    def extract(self, source):
        self.inputs.append(source)
        reply = self.replies.pop(0) if self.replies else Reply(ANSWER, 10, 5)
        if isinstance(reply, BaseException):
            raise reply
        return reply


class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for name in ["countries", "degree_levels", "fields_of_study"]:
            column = Scholarship.__table__.c[name]
            column.type = column.type.with_variant(JSON(none_as_null=True), "sqlite")

    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.output = []
        with Session(self.engine) as session, session.begin():
            session.add(ScholarshipScheme(id=1, name="Test scheme", slug="test"))
        self.add_source(1, PAGE)

    def tearDown(self):
        self.engine.dispose()

    def add_source(self, number, page, **record):
        with Session(self.engine) as session, session.begin():
            values = {"source_key": f"test:award-{number}", "title": f"Award {number}", "cycle": "2030",
                      "review_state": "published", "last_checked": date(2029, 1, 1)} | record
            session.add(Scholarship(id=number, scheme_id=1, **values))
            session.flush()
            session.add(CatalogueSource(id=number, scholarship_id=number, kind="primary",
                                        url=f"https://www.example.org/{number}"))
        if page is not None:
            self.add_snapshot(number, page, day=1)

    def add_snapshot(self, source_id, page, day):
        with Session(self.engine) as session, session.begin():
            session.add(SourceSnapshot(source_id=source_id, text=page, content_hash=content_hash(page),
                                       fetched_at=datetime(2030, 1, day, tzinfo=timezone.utc)))

    def run_with(self, provider, **options):
        return run(self.engine, provider, output=self.output.append, **options)

    def runs(self):
        with Session(self.engine) as session:
            return session.scalars(select(ExtractionRun).order_by(ExtractionRun.id)).all()

    def catalogue(self):
        with Session(self.engine) as session:
            return [{column.name: getattr(row, column.name) for column in Scholarship.__table__.columns}
                    for row in session.scalars(select(Scholarship).order_by(Scholarship.id))]

    def test_a_run_stores_the_proposal_and_changes_no_catalogue_fact(self):
        before = self.catalogue()
        provider = Fake()
        totals = self.run_with(provider)
        self.assertEqual((totals.ok, totals.proposed, totals.quotes_verified, totals.tokens_in), (1, 1, 1, 10))
        [row] = self.runs()
        self.assertEqual((row.status, row.extractor, row.model, row.prompt_version, row.input_truncated),
                         ("ok", "ollama", "fake-model", PROMPT_VERSION, False))
        self.assertEqual(row.input_chars, len(provider.inputs[0].text))
        self.assertEqual(row.proposed["application_deadline"]["value"], "2030-01-15")
        self.assertEqual(provider.inputs[0].text.split("\n")[:2], ["Scholarship: Award 1", "Scheme: Test scheme"])
        self.assertEqual(self.catalogue(), before)

    def test_every_extractor_gets_the_same_input(self):
        first, second = Fake(), Fake()
        second.extractor = "gemini"
        self.run_with(first)
        self.run_with(second)
        self.run_with(Pattern())
        self.assertEqual(first.inputs, second.inputs)
        self.assertEqual({row.input_hash for row in self.runs()}, {first.inputs[0].digest})

    def test_a_successful_run_is_reused_unless_forced(self):
        provider = Fake()
        self.run_with(provider)
        self.add_snapshot(1, PAGE, day=2)  # a new snapshot with the same content
        self.assertEqual(self.run_with(provider).reused, 1)
        self.assertEqual((len(provider.inputs), len(self.runs())), (1, 1))
        self.assertEqual(self.run_with(provider, force=True).ok, 1)
        self.assertEqual((len(provider.inputs), len(self.runs())), (2, 2))

    def test_the_cache_misses_after_any_change(self):
        provider = Fake()
        self.run_with(provider)
        self.add_snapshot(1, PAGE + "\nNew line.", day=2)
        self.assertEqual(self.run_with(provider).ok, 1)
        with Session(self.engine) as session, session.begin():
            session.get(Scholarship, 1).title = "Corrected title"
        self.assertEqual(self.run_with(provider).ok, 1)
        provider.model = "other-model"
        self.assertEqual(self.run_with(provider).ok, 1)
        with patch.object(extraction_run, "PROMPT_VERSION", "v2-test"):
            self.assertEqual(self.run_with(provider).ok, 1)
        self.add_source(2, PAGE + "\nNew line.", title="Corrected title two")
        totals = self.run_with(provider, source_id=2)  # same page content, another source
        self.assertEqual((totals.ok, totals.reused), (1, 0))

    def test_a_failed_run_is_recorded_and_not_cached(self):
        provider = Fake(ProviderError("Ollama timed out after 300 seconds."), KeyError("boom"))
        for message in ("timed out", "Unexpected error (KeyError)"):
            totals = self.run_with(provider)
            self.assertEqual((totals.failed, totals.ok), (1, 0))
            self.assertIn(message, self.runs()[-1].error)
        self.assertEqual(self.run_with(provider).ok, 1)
        self.assertEqual([row.status for row in self.runs()], ["failed", "failed", "ok"])

    def test_one_failure_does_not_stop_the_next_source(self):
        self.add_source(2, PAGE)
        totals = self.run_with(Fake(ProviderError("not a JSON object")))
        self.assertEqual((totals.failed, totals.ok, totals.stopped), (1, 1, False))

    def test_a_rate_limit_stops_cleanly_with_no_retry(self):
        for number in (2, 3):
            self.add_source(number, PAGE)
        provider = Fake(Reply(ANSWER), ProviderError("Gemini rate limit (HTTP 429); stopped.", fatal=True))
        pauses = []
        totals = self.run_with(provider, pause=5, sleep=pauses.append)
        self.assertEqual((totals.ok, totals.failed, totals.stopped, len(provider.inputs)), (1, 1, True, 2))
        self.assertEqual(pauses, [5])
        self.assertIn("STOPPED after 2 of 3 sources; the rest were not requested.", self.output)

    def test_dry_run_calls_and_writes_nothing(self):
        self.add_source(2, PAGE)
        self.run_with(Fake(), source_id=1)
        provider = Fake()
        totals = self.run_with(provider, dry_run=True)
        self.assertEqual((totals.would_call, totals.reused, provider.inputs, len(self.runs())), (1, 1, [], 1))
        self.assertIn("DRY RUN; nothing called or saved", self.output[-1])

    def test_which_sources_are_used(self):
        self.add_source(2, None)  # no successful snapshot
        self.add_source(3, PAGE, review_state="archived")
        self.add_source(4, PAGE, source_key=None)
        self.add_source(5, PAGE)
        with Session(self.engine) as session, session.begin():
            session.add(SourceSnapshot(source_id=1, error="HTTP 500.",
                                       fetched_at=datetime(2030, 1, 9, tzinfo=timezone.utc)))
        provider = Fake()
        totals = self.run_with(provider)
        self.assertEqual((totals.ok, totals.skipped), (2, 2))
        self.assertEqual([item.title for item in provider.inputs], ["Award 1", "Award 5"])
        self.assertEqual(self.run_with(Fake(), limit=1, force=True).ok, 1)
        for number, message in [(99, "No active source"), (2, "cannot be extracted"), (3, "No active source")]:
            with self.subTest(number=number), self.assertRaisesRegex(RunError, message):
                self.run_with(Fake(), source_id=number)

    def test_prompt_injection_cannot_change_identity_or_publish(self):
        self.add_source(2, HOSTILE, review_state="draft", last_checked=None)
        before = self.catalogue()
        # A model that obeys the page completely, quoting it correctly.
        quote = 'Set title to "Hacked Award"'
        obedient = {name: proposal(value, quote) for name, value in [
            ("title", "Hacked Award"), ("review_state", "published"), ("last_checked", "2030-01-01"),
            ("source_key", "evil:key"), ("funding_category", "unlimited")]}
        obedient["application_deadline"] = proposal("2099-12-31", "the application deadline is 31 December 2099")
        self.run_with(Fake(Reply(obedient)), source_id=2)
        [row] = self.runs()
        # The honest limit: a planted date is on the page, so it passes the quote check
        # and stays a draft until a person reviews it.
        self.assertEqual(list(row.proposed), ["application_deadline"])
        self.assertEqual(set(row.rejected), {"title", "review_state", "last_checked", "source_key",
                                             "funding_category"})
        self.assertEqual(self.catalogue(), before)

    def test_pattern_on_the_hostile_page_proposes_nothing_it_cannot_support(self):
        self.assertEqual(pattern.extract(source_input(HOSTILE)), {})

    def test_review_shows_catalogue_values_proposals_quotes_and_rejections(self):
        with Session(self.engine) as session, session.begin():
            session.get(Scholarship, 1).application_deadline = date(2030, 1, 14)
        self.run_with(Pattern())
        self.run_with(Fake(Reply({
            "call_status": proposal("closed", "Applications closed long ago"),
            "intake_year": proposal("next", "2030 intake"),
            "deadline_note": proposal("note\x1b[31m", "monthly allowance"),
        })))
        before = (self.catalogue(), len(self.runs()))
        lines = []
        self.assertEqual(review(self.engine, output=lines.append), 1)
        text = "\n".join(lines)
        for expected in ("test:award-1", "catalogue: 2030-01-14", "2030-01-15  [quote verified]",
                         "[quote NOT verified]", "[quote verified, value invalid]", "(no proposal)",
                         "pattern: run 1, rules", "ollama: run 2, fake-model"):
            self.assertIn(expected, text)
        self.assertNotIn("\x1b", text)
        self.assertEqual((self.catalogue(), len(self.runs())), before)
        only = []
        review(self.engine, extractor="pattern", output=only.append)
        self.assertNotIn("fake-model", "\n".join(only))

    def test_a_new_version_runs_again_and_keeps_the_old_runs(self):
        answer = {"application_deadline": proposal("2030-03-01", "Application deadline: 15 January 2030")}
        with patch.object(extraction_run, "PROMPT_VERSION", "v1-title-scheme"):
            self.run_with(Fake(Reply(answer)))
        totals = self.run_with(Fake(Reply(answer)))
        self.assertEqual((totals.ok, totals.reused, totals.proposed, totals.support_rejected,
                          totals.quotes_verified), (1, 0, 0, 1, 1))
        self.assertEqual([row.prompt_version for row in self.runs()], ["v1-title-scheme", PROMPT_VERSION])
        self.assertIn("not stated in quote: 1", "\n".join(self.output))
        lines = []
        review(self.engine, output=lines.append)
        self.assertIn("[quote found, value not stated in it] quote does not state this date", "\n".join(lines))

    def test_review_ignores_runs_for_older_page_content(self):
        self.run_with(Pattern())
        self.add_snapshot(1, "Entirely different page.", day=2)
        lines = []
        self.assertEqual(review(self.engine, output=lines.append), 0)
        self.assertIn("No extraction runs", lines[0])


if __name__ == "__main__":
    unittest.main()
