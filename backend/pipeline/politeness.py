"""Polite fetching: obey robots.txt and leave time between requests to one host.

robots.txt is downloaded with the safe fetcher, because RobotFileParser.read()
would use urllib and skip the address checks. The standard parser only parses it.
"""
from contextlib import contextmanager
import time
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from pipeline import official_page
from pipeline.official_page import USER_AGENT, FetchError

MIN_DELAY = 5  # seconds between requests to the same host
MAX_CRAWL_DELAY = 60  # a site asking for more is skipped rather than ignored
ROBOTS_TIMEOUT = 15  # seconds for robots.txt; if it cannot be read the host is skipped


class Politeness:
    """One per run: remembers each host's rules and its last request."""

    def __init__(self, clock=time.monotonic, sleep=time.sleep):
        self.clock = clock
        self.sleep = sleep
        self.finished = {}  # host -> when its last request ended
        self.rules = {}  # host -> RobotFileParser, or the FetchError that blocks it

    def fetch(self, url):
        return official_page.fetch(url, gate=self.gate)

    @contextmanager
    def gate(self, url):
        """Used for each page request, including every redirect hop."""
        host = urlsplit(url).hostname
        rules = self.rules_for(host)
        if not rules.can_fetch(USER_AGENT, url):
            raise FetchError("A robots.txt rule disallows this page.")
        delay = max(MIN_DELAY, rules.crawl_delay(USER_AGENT) or 0)
        if delay > MAX_CRAWL_DELAY:
            raise FetchError(f"robots.txt asks for {delay} seconds between requests.")
        with self.spaced(url, delay):
            yield

    @contextmanager
    def spaced(self, url, delay=MIN_DELAY):
        host = urlsplit(url).hostname
        if host in self.finished:
            wait = self.finished[host] + delay - self.clock()
            if wait > 0:
                self.sleep(wait)
        try:
            yield
        finally:
            self.finished[host] = self.clock()

    def rules_for(self, host):
        if host not in self.rules:
            self.rules[host] = self.load_rules(host)
        rules = self.rules[host]
        if isinstance(rules, FetchError):
            raise FetchError(str(rules))
        return rules

    def load_rules(self, host):
        parser = RobotFileParser()
        netloc = f"[{host}]" if ":" in host else host
        try:
            page = official_page.fetch(f"https://{netloc}/robots.txt", accept=None, gate=self.spaced,
                                       timeout=ROBOTS_TIMEOUT)
        except FetchError as error:
            # As the standard library does: 401 and 403 mean keep out, and other
            # 4xx mean there are no rules. When the rules cannot be read at all
            # (429, server error, network error) the host is skipped for this run.
            if error.status in (401, 403):
                return FetchError(f"robots.txt answered HTTP {error.status}, so the whole host is treated as closed.")
            if error.status is not None and 400 <= error.status < 500 and error.status != 429:
                parser.allow_all = True
                return parser
            if error.timed_out:
                return FetchError(f"robots.txt timed out (limit {ROBOTS_TIMEOUT} seconds), so the host was skipped.")
            return FetchError(f"robots.txt could not be read: {error}")
        parser.parse(page.body.decode("utf-8-sig", errors="replace").splitlines())
        return parser
