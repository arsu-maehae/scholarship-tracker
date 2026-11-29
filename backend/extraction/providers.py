"""Gemini and Ollama over plain HTTP: one attempt each, no retries, no SDK.

Only the prompt and the input built by inputs.py are sent. The API key goes in a
header, redirects are refused so it cannot follow one, and no error message
contains the key, the prompt or a response body.
"""
from dataclasses import dataclass
import http.client
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from extraction import PROMPT_FILE

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/"
GEMINI_MODEL = "gemini-3.5-flash-lite"  # Listed with a free tier on Google's pricing page, 2026-11-29.
GEMINI_TIMEOUT = 60
GEMINI_PAUSE = 5  # seconds between requests, to stay inside the free tier
OLLAMA_HOST = "http://localhost:11434"
OLLAMA_MODEL = "gemma4:e4b"
OLLAMA_FALLBACK = "gemma4:e2b"
OLLAMA_TIMEOUT = 300  # the first call also loads the model
OLLAMA_CONTEXT = 8192  # tokens; the default is too small to be sure the input fits
MAX_OUTPUT_TOKENS = 4096
MAX_RESPONSE_BYTES = 1_000_000
NOT_CONFIGURED = ("Gemini not configured, skipped. To enable it, set GEMINI_API_KEY and "
                  "GEMINI_FREE_TIER_CONFIRMED=true in .env (a project with no billing).")


def _field(value):
    return {"type": "object", "properties": {"value": value, "quote": {"type": "string"}},
            "required": ["value", "quote"], "additionalProperties": False}


_TEXT = {"type": "string"}
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "application_opens": _field(_TEXT),
        "application_deadline": _field(_TEXT),
        "deadline_note": _field(_TEXT),
        "funding_category": _field({"type": "string", "enum": ["full", "tuition_only", "partial", "unknown"]}),
        "degree_levels": _field({"type": "array", "items": {
            "type": "string", "enum": ["bachelor", "master", "phd", "master_phd"]}}),
        "countries": _field({"type": "array", "items": _TEXT}),
        "intake_year": _field({"type": "integer"}),
        "call_status": _field({"type": "string", "enum": ["open", "upcoming", "closed", "unknown"]}),
    },
}


class ProviderError(Exception):
    """A recorded failed run. fatal means the next source would fail the same way."""

    def __init__(self, message, fatal=False, tokens_in=None, tokens_out=None):
        super().__init__(message)
        self.fatal, self.tokens_in, self.tokens_out = fatal, tokens_in, tokens_out


class ConfigError(Exception):
    """The provider cannot be used at all; nothing is recorded."""


@dataclass
class Reply:
    answer: dict
    tokens_in: int | None = None
    tokens_out: int | None = None


def prompt():
    return (Path(__file__).parent / "prompts" / PROMPT_FILE).read_text(encoding="utf-8")


class _NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def send(request, timeout, local=False):
    """Return the response body. The one place that opens a connection."""
    handlers = [_NoRedirects()]
    if local:
        handlers.append(ProxyHandler({}))  # never send a local call through a proxy
    with build_opener(*handlers).open(request, timeout=timeout) as response:
        body = response.read(MAX_RESPONSE_BYTES + 1)
    if len(body) > MAX_RESPONSE_BYTES:
        raise ProviderError("The response was too large.")
    return body


def _no_constants(name):
    raise ValueError(f"{name} is not JSON")


def parse_json(text):
    return json.loads(text, parse_constant=_no_constants)


def call_json(name, url, timeout, payload=None, headers=None, local=False, transport=send):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(url, data=data, headers={"Content-Type": "application/json", **(headers or {})},
                      method="GET" if payload is None else "POST")
    try:
        result = parse_json(transport(request, timeout, local))
    except HTTPError as error:
        if error.code == 429:
            raise ProviderError(f"{name} rate limit (HTTP 429); stopped.", fatal=True) from None
        # 5xx may pass; other statuses mean the key, model or request is wrong.
        raise ProviderError(f"{name} request failed (HTTP {error.code}).", fatal=error.code < 500) from None
    except TimeoutError:
        raise ProviderError(f"{name} timed out after {timeout} seconds.") from None
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise ProviderError(f"{name} timed out after {timeout} seconds.") from None
        raise ProviderError(f"{name} could not be reached ({type(error.reason).__name__}).") from None
    except (OSError, http.client.HTTPException) as error:
        raise ProviderError(f"{name} connection failed ({type(error).__name__}).") from None
    except (ValueError, RecursionError):
        raise ProviderError(f"{name} did not answer with JSON.") from None
    if not isinstance(result, dict):
        raise ProviderError(f"{name} answered with an unexpected shape.")
    return result


def parse_answer(name, text, tokens_in, tokens_out):
    try:
        answer = parse_json(text)
    except (ValueError, TypeError, RecursionError):
        answer = None
    if not isinstance(answer, dict):
        raise ProviderError(f"{name} model output was not a JSON object.", tokens_in=tokens_in, tokens_out=tokens_out)
    return Reply(answer, tokens_in, tokens_out)


def count(value):
    return value if type(value) is int and 0 <= value < 2**31 else None


class Gemini:
    extractor = "gemini"

    def __init__(self, api_key, model=GEMINI_MODEL, transport=send):
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", model):
            raise ConfigError("GEMINI_MODEL is not a valid model name.")
        if not api_key.isascii() or not api_key.isprintable() or " " in api_key:
            raise ConfigError("GEMINI_API_KEY has characters a key cannot contain.")
        self._key, self.model, self._transport = api_key, model, transport

    def extract(self, source):
        payload = {
            "systemInstruction": {"parts": [{"text": prompt()}]},
            "contents": [{"role": "user", "parts": [{"text": source.text}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": MAX_OUTPUT_TOKENS,
                                 "responseMimeType": "application/json", "responseJsonSchema": SCHEMA},
        }
        envelope = call_json("Gemini", GEMINI_URL + quote(self.model) + ":generateContent", GEMINI_TIMEOUT,
                             payload, {"x-goog-api-key": self._key}, transport=self._transport)
        usage = envelope.get("usageMetadata")
        usage = usage if isinstance(usage, dict) else {}
        tokens = count(usage.get("promptTokenCount")), count(usage.get("candidatesTokenCount"))
        try:
            candidate = envelope["candidates"][0]
            if candidate.get("finishReason") != "STOP":
                raise ProviderError("Gemini response was incomplete or blocked.",
                                    tokens_in=tokens[0], tokens_out=tokens[1])
            text = "".join(part.get("text", "") for part in candidate["content"]["parts"]
                           if not part.get("thought"))
        except (KeyError, IndexError, TypeError, AttributeError):
            raise ProviderError("Gemini response had no answer.", tokens_in=tokens[0], tokens_out=tokens[1]) from None
        return parse_answer("Gemini", text, *tokens)


def gemini_from_env(env, transport=send):
    """A Gemini provider, or None when it is not configured: then nothing is sent."""
    key = (env.get("GEMINI_API_KEY") or "").strip()
    if not key or (env.get("GEMINI_FREE_TIER_CONFIRMED") or "").strip().lower() != "true":
        return None
    return Gemini(key, (env.get("GEMINI_MODEL") or "").strip() or GEMINI_MODEL, transport)


class Ollama:
    extractor = "ollama"

    def __init__(self, host=OLLAMA_HOST, model=OLLAMA_MODEL, transport=send):
        parts = urlsplit(host)
        if parts.scheme != "http" or parts.hostname not in ("localhost", "127.0.0.1", "::1"):
            raise ConfigError("OLLAMA_HOST must be a local address such as http://localhost:11434.")
        self.host, self.model, self._transport = host.rstrip("/"), model, transport

    def select_model(self):
        """Use the configured model, or the fallback only if it is not installed."""
        try:
            listing = call_json("Ollama", self.host + "/api/tags", 10, local=True, transport=self._transport)
        except ProviderError as error:
            raise ConfigError(f"Ollama is not running at {self.host}. Start Ollama and try again. ({error})") from None
        models = listing.get("models")
        installed = {item.get("name") for item in models if isinstance(item, dict)} if isinstance(models, list) else set()
        for name in (self.model, OLLAMA_FALLBACK):
            full = name if ":" in name else name + ":latest"
            if full in installed:
                note = None if name == self.model else f"{self.model} is not installed; using {name}."
                self.model = full
                return note
        raise ConfigError(f"Neither {self.model} nor {OLLAMA_FALLBACK} is installed. Run: ollama pull {self.model}")

    def extract(self, source):
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": prompt()}, {"role": "user", "content": source.text}],
            "format": SCHEMA,
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_ctx": OLLAMA_CONTEXT, "num_predict": MAX_OUTPUT_TOKENS},
        }
        envelope = call_json("Ollama", self.host + "/api/chat", OLLAMA_TIMEOUT, payload,
                             local=True, transport=self._transport)
        tokens = count(envelope.get("prompt_eval_count")), count(envelope.get("eval_count"))
        if envelope.get("done_reason") == "length":
            raise ProviderError("Ollama answer was cut off at the output limit.",
                                tokens_in=tokens[0], tokens_out=tokens[1])
        message = envelope.get("message")
        text = message.get("content") if isinstance(message, dict) else None
        return parse_answer("Ollama", text, *tokens)


def ollama_from_env(env, transport=send):
    return Ollama((env.get("OLLAMA_HOST") or "").strip() or OLLAMA_HOST,
                  (env.get("OLLAMA_MODEL") or "").strip() or OLLAMA_MODEL, transport)
