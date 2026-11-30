"""Offline tests for the safe fetcher and politeness rules. No network is used.

Run from backend: python -m unittest discover -s tests -p "test_pipeline*.py" -v
"""
import gzip
import time
import unittest
from unittest.mock import patch
import zlib

from fake_http import PUBLIC, Response, redirect, web
from pipeline import official_page
from pipeline.official_page import (
    MAX_BYTES, USER_AGENT, FetchError, PinnedHTTPS, fetch, is_public, normalize_public_https_url, resolve_public,
)
from pipeline.politeness import Politeness

URL = "https://www.example.org/award"
ROBOTS = "https://www.example.org/robots.txt"


def text_response(body, status=200):
    return Response(status, body.encode(), content_type="text/plain")


class AddressTests(unittest.TestCase):
    def test_urls_must_be_public_https(self):
        for url in ("http://www.example.org/", "https://localhost/", "https://127.0.0.1/", "https://[::1]/",
                    "https://10.0.0.1/", "https://169.254.169.254/latest/meta-data/", "https://printer.local/",
                    "https://user:secret@www.example.org/", "https://www.example.org:8443/", "https://intranet/",
                    "ftp://www.example.org/", "https://www.example.org/a b", "", None):
            with self.subTest(url=url), self.assertRaises(FetchError):
                normalize_public_https_url(url)

    def test_fragment_is_dropped_and_non_ascii_path_encoded_once(self):
        normalized = normalize_public_https_url("https://WWW.Example.org/ทุน?x=%20#part")
        self.assertEqual(normalized, "https://www.example.org/%E0%B8%97%E0%B8%B8%E0%B8%99?x=%20")
        self.assertEqual(normalize_public_https_url(normalized), normalized)

    def test_non_public_addresses(self):
        for address in ("127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.1.1", "169.254.169.254", "100.64.0.1",
                        "0.0.0.0", "224.0.0.1", "240.0.0.1", "::1", "fe80::1", "fd00:ec2::254", "ff02::1",
                        "fec0::1", "::ffff:127.0.0.1", "::ffff:10.0.0.1", "2002:7f00:1::", "64:ff9b::a00:1"):
            with self.subTest(address=address):
                self.assertFalse(is_public(address))
        for address in (PUBLIC, "8.8.8.8", "2606:4700:4700::1111"):
            with self.subTest(address=address):
                self.assertTrue(is_public(address))

    def test_one_private_address_rejects_the_whole_host(self):
        with web({}, dns={"www.example.org": [PUBLIC, "127.0.0.1"]}) as requests:
            with self.assertRaisesRegex(FetchError, "non-public"):
                fetch(URL)
        self.assertEqual(requests, [])

    def test_ipv4_addresses_come_first(self):
        mixed = ["2606:4700::1", "93.184.216.34", "2606:4700::2", "8.8.8.8"]
        with web({}, dns={"www.example.org": mixed}):
            self.assertEqual(resolve_public("www.example.org"),
                             ["93.184.216.34", "8.8.8.8", "2606:4700::1", "2606:4700::2"])


class ConnectionFallbackTests(unittest.TestCase):
    def connect(self, addresses, reachable, deadline=60):
        attempted = []

        class Socket:
            def settimeout(self, value):
                self.timeout = value

        def create_connection(target, timeout):
            attempted.append(target[0])
            if target[0] not in reachable:
                raise OSError(101, "Network is unreachable")
            return Socket()

        connection = PinnedHTTPS("www.example.org", addresses, time.monotonic() + deadline)
        with patch.object(official_page.socket, "create_connection", create_connection), \
                patch.object(connection.tls, "wrap_socket", lambda raw, server_hostname: raw):
            connection.connect()
        return attempted, connection.sock

    def test_falls_back_to_the_next_address(self):
        attempted, sock = self.connect(["93.184.216.34", "2606:4700::1"], reachable={"2606:4700::1"})
        self.assertEqual(attempted, ["93.184.216.34", "2606:4700::1"])
        self.assertIsNotNone(sock)

    def test_every_address_failing_raises(self):
        with self.assertRaises(OSError):
            self.connect(["93.184.216.34", "2606:4700::1"], reachable=set())

    def test_no_attempt_after_the_deadline(self):
        with self.assertRaises(TimeoutError):
            self.connect(["93.184.216.34"], reachable={"93.184.216.34"}, deadline=-1)


class FetchTests(unittest.TestCase):
    def test_page_and_identifying_headers(self):
        with web({URL: Response(body=b"<p>Hello</p>")}) as requests:
            page = fetch(URL)
        self.assertEqual((page.status, page.final_url, page.content_type, page.charset, page.body),
                         (200, URL, "text/html", "utf-8", b"<p>Hello</p>"))
        headers = requests[0][1]
        self.assertEqual(headers["User-Agent"], USER_AGENT)
        self.assertIn("https://github.com/", USER_AGENT)

    def test_redirect_is_followed_and_reported(self):
        with web({URL: redirect("/new"), "https://www.example.org/new": Response(body=b"moved")}):
            page = fetch(URL)
        self.assertEqual((page.final_url, page.body), ("https://www.example.org/new", b"moved"))

    def test_redirects_to_private_places_are_refused(self):
        for location in ("http://127.0.0.1/", "https://127.0.0.1/", "https://[::1]/", "https://localhost/",
                         "https://169.254.169.254/latest/", "https://internal.example.org/"):
            with self.subTest(location=location), \
                    web({URL: redirect(location)}, dns={"internal.example.org": ["192.168.0.5"]}) as requests:
                with self.assertRaises(FetchError):
                    fetch(URL)
                self.assertEqual([url for url, _ in requests], [URL])

    def test_redirect_loop_and_limit(self):
        with web({URL: redirect("/b"), "https://www.example.org/b": redirect("/award")}):
            with self.assertRaisesRegex(FetchError, "loop"):
                fetch(URL)
        chain = {f"https://www.example.org/{i}": redirect(f"/{i + 1}") for i in range(6)}
        with web(chain) as requests:
            with self.assertRaisesRegex(FetchError, "Too many"):
                fetch("https://www.example.org/0")
        self.assertEqual(len(requests), official_page.MAX_REDIRECTS + 1)

    def test_failures_keep_what_the_server_said(self):
        with web({URL: Response(503)}):
            with self.assertRaises(FetchError) as caught:
                fetch(URL)
        error = caught.exception
        self.assertEqual((error.status, error.final_url, error.content_type), (503, URL, "text/html"))

    def test_unsupported_content_type(self):
        with web({URL: Response(body=b"%PDF", content_type="application/pdf")}):
            with self.assertRaisesRegex(FetchError, "Unsupported content type: application/pdf") as caught:
                fetch(URL)
        self.assertEqual((caught.exception.status, caught.exception.content_type), (200, "application/pdf"))

    def test_size_limit_declared_or_actual(self):
        for response in (Response(body=b"x" * (MAX_BYTES + 1)),
                         Response(headers={"Content-Length": str(MAX_BYTES + 1)})):
            with web({URL: response}), self.assertRaisesRegex(FetchError, "size limit"):
                fetch(URL)

    def test_size_limit_is_5_mb_and_a_page_up_to_it_is_accepted(self):
        self.assertEqual(MAX_BYTES, 5 * 1024 * 1024)
        with web({URL: Response(body=b"x" * MAX_BYTES, headers={"Content-Length": str(MAX_BYTES)})}):
            self.assertEqual(len(fetch(URL).body), MAX_BYTES)
        with web({URL: Response(body=b"x" * (MAX_BYTES + 1))}), self.assertRaisesRegex(FetchError, "5 MB size limit"):
            fetch(URL)

    def test_timeouts_are_marked_and_other_failures_are_not(self):
        for answer, timed_out in ((TimeoutError(), True), (ConnectionResetError(), False)):
            with self.subTest(answer=answer), web({URL: answer}), self.assertRaises(FetchError) as caught:
                fetch(URL)
            self.assertIs(caught.exception.timed_out, timed_out)

    def test_cut_off_and_timed_out_pages(self):
        for response, message in ((Response(body=b"half", missing=100), "closed before"),
                                  (TimeoutError(), "TimeoutError"),
                                  (ConnectionResetError(), "ConnectionResetError")):
            with self.subTest(message=message), web({URL: response}):
                with self.assertRaisesRegex(FetchError, message):
                    fetch(URL)


PAGE = b"<p>Compressed scholarship page [TEST].</p>" * 50


def raw_deflate(body):
    packer = zlib.compressobj(wbits=-zlib.MAX_WBITS)
    return packer.compress(body) + packer.flush()


def encoded(body, encoding):
    return Response(body=body, headers={"Content-Encoding": encoding, "Content-Length": str(len(body))})


class CompressionTests(unittest.TestCase):
    def fetched(self, response):
        with web({URL: response}):
            return fetch(URL).body

    def refused(self, response, message):
        with self.assertRaisesRegex(FetchError, message) as caught:
            self.fetched(response)
        self.assertEqual((caught.exception.status, caught.exception.final_url), (200, URL))

    def test_normal_gzip_and_deflate_pages(self):
        for encoding, body in (("gzip", gzip.compress(PAGE)), ("x-gzip", gzip.compress(PAGE)),
                               ("GZip", gzip.compress(PAGE)), ("deflate", zlib.compress(PAGE)),
                               ("deflate", raw_deflate(PAGE)), ("identity", PAGE)):
            with self.subTest(encoding=encoding, size=len(body)):
                self.assertEqual(self.fetched(encoded(body, encoding)), PAGE)
        # We still ask servers not to compress.
        with web({URL: Response()}) as requests:
            fetch(URL)
        self.assertEqual(requests[0][1]["Accept-Encoding"], "identity")

    def test_the_limit_applies_after_decompression(self):
        full, over = b"x" * MAX_BYTES, b"x" * (MAX_BYTES + 1)
        for encoding, pack in (("gzip", gzip.compress), ("deflate", zlib.compress), ("deflate", raw_deflate)):
            with self.subTest(encoding=encoding, pack=pack.__name__):
                self.assertEqual(len(self.fetched(encoded(pack(full), encoding))), MAX_BYTES)
                self.assertLess(len(pack(over)), 20_000)  # small download, large page
                self.refused(encoded(pack(over), encoding), "5 MB size limit")
        # A far larger page is stopped at the limit too.
        self.refused(encoded(gzip.compress(b"x" * (20 * MAX_BYTES)), "gzip"), "5 MB size limit")

    def test_the_limit_applies_to_the_download_as_well(self):
        self.refused(Response(body=b"x" * (MAX_BYTES + 1), headers={"Content-Encoding": "gzip"}), "5 MB size limit")

    def test_malformed_responses(self):
        good = gzip.compress(PAGE)
        for encoding, body in (("gzip", b"x"), ("gzip", b""), ("gzip", PAGE), ("gzip", good[:-5]),
                               ("gzip", good[:len(good) // 2]), ("gzip", good + b"extra"),
                               ("gzip", good + good), ("deflate", b"\xff\xff\xff"),
                               ("deflate", zlib.compress(PAGE)[:-3]), ("gzip", zlib.compress(PAGE))):
            with self.subTest(encoding=encoding, body=body[:12]):
                self.refused(encoded(body, encoding), "damaged or incomplete")

    def test_other_encodings_are_refused(self):
        for encoding in ("br", "zstd", "compress", "gzip, gzip", "gzip, br"):
            with self.subTest(encoding=encoding):
                self.refused(encoded(gzip.compress(PAGE), encoding), "Unsupported content encoding")
        two_headers = encoded(gzip.compress(PAGE), "gzip")
        two_headers.headers["Content-Encoding"] = "br"
        self.refused(two_headers, "Unsupported content encoding")

    def test_a_compressed_robots_file_is_obeyed(self):
        rules = encoded(gzip.compress(b"User-agent: *\nDisallow: /award\n"), "gzip")
        with web({ROBOTS: rules, URL: Response()}):
            with self.assertRaisesRegex(FetchError, "robots.txt rule disallows"):
                Politeness(sleep=lambda _: None).fetch(URL)


class PolitenessTests(unittest.TestCase):
    def setUp(self):
        self.now = 1000.0
        self.sleeps = []

        def sleep(seconds):
            self.sleeps.append(seconds)
            self.now += seconds

        self.polite = Politeness(clock=lambda: self.now, sleep=sleep)

    def test_disallowed_page_is_not_requested(self):
        pages = {ROBOTS: text_response("User-agent: *\nDisallow: /award\n"), URL: Response()}
        with web(pages) as requests:
            with self.assertRaisesRegex(FetchError, "robots.txt rule disallows"):
                self.polite.fetch(URL)
        self.assertEqual([url for url, _ in requests], [ROBOTS])

    def test_rules_aimed_at_this_project(self):
        rules = "User-agent: ScholarshipTracker\nDisallow: /\n\nUser-agent: *\nAllow: /\n"
        with web({ROBOTS: text_response(rules), URL: Response()}):
            with self.assertRaisesRegex(FetchError, "robots.txt"):
                self.polite.fetch(URL)

    def test_robots_is_read_once_per_host_and_requests_are_spaced(self):
        other = "https://www.example.org/other"
        elsewhere = "https://www.example.net/page"
        pages = {ROBOTS: text_response("User-agent: *\nDisallow: /private\n"),
                 URL: Response(), other: Response(), elsewhere: Response()}
        with web(pages) as requests:
            self.polite.fetch(URL)
            self.polite.fetch(other)
            self.polite.fetch(elsewhere)
        self.assertEqual([url for url, _ in requests],
                         [ROBOTS, URL, other, "https://www.example.net/robots.txt", elsewhere])
        # Waits: after robots.txt, between the two pages, and after the other host's
        # robots.txt. Changing to a new host needs no wait.
        self.assertEqual(self.sleeps, [5, 5, 5])

    def test_crawl_delay_is_honoured_or_the_host_skipped(self):
        with web({ROBOTS: text_response("User-agent: *\nCrawl-delay: 12\n"), URL: Response()}):
            self.polite.fetch(URL)
        self.assertEqual(self.sleeps, [12])
        slow = Politeness(clock=lambda: self.now, sleep=lambda _: None)
        with web({ROBOTS: text_response("User-agent: *\nCrawl-delay: 600\n"), URL: Response()}) as requests:
            with self.assertRaisesRegex(FetchError, "600 seconds"):
                slow.fetch(URL)
        self.assertEqual([url for url, _ in requests], [ROBOTS])

    def test_missing_or_forbidden_robots_file(self):
        with web({URL: Response(body=b"ok")}):
            self.assertEqual(self.polite.fetch(URL).body, b"ok")
        for status in (401, 403):
            with self.subTest(status=status), web({ROBOTS: Response(status), URL: Response()}) as requests:
                with self.assertRaisesRegex(FetchError, f"robots.txt answered HTTP {status}"):
                    Politeness(clock=lambda: self.now, sleep=lambda _: None).fetch(URL)
                self.assertEqual([url for url, _ in requests], [ROBOTS])

    def test_unreadable_robots_file_skips_the_host_and_says_why(self):
        for answer, why in ((Response(500), "could not be read: HTTP 500"),
                            (Response(429), "could not be read: HTTP 429"),
                            (TimeoutError(), r"timed out \(limit 15 seconds\)"),
                            (redirect("http://www.example.org/r"), "could not be read")):
            polite = Politeness(clock=lambda: self.now, sleep=lambda _: None)
            with self.subTest(why=why), web({ROBOTS: answer, URL: Response()}) as requests:
                for _ in range(2):
                    with self.assertRaisesRegex(FetchError, why):
                        polite.fetch(URL)
                self.assertEqual([url for url, _ in requests], [ROBOTS])

    def test_robots_file_gets_its_own_longer_limits(self):
        with web({URL: Response()}) as requests:
            self.polite.fetch(URL)
        self.assertEqual(requests.limits[ROBOTS], (15, 15))
        self.assertEqual(requests.limits[URL], (official_page.CONNECT_TIMEOUT, official_page.READ_TIMEOUT))
        # With several addresses the 15 seconds are shared, never below the usual 5.
        for count, connect in ((2, 7.5), (6, 5)):
            addresses = [f"93.184.216.{n}" for n in range(1, count + 1)]
            with self.subTest(count=count), web({}, dns={"www.example.org": addresses}) as requests:
                Politeness(clock=lambda: self.now, sleep=lambda _: None).rules_for("www.example.org")
            self.assertEqual(requests.limits[ROBOTS], (connect, 15))

    def test_redirect_target_host_has_its_own_rules(self):
        target = "https://other.example.org/page"
        pages = {URL: redirect(target), target: Response(),
                 "https://other.example.org/robots.txt": text_response("User-agent: *\nDisallow: /\n")}
        with web(pages) as requests:
            with self.assertRaisesRegex(FetchError, "robots.txt rule disallows") as caught:
                self.polite.fetch(URL)
        self.assertEqual(caught.exception.final_url, target)
        self.assertNotIn(target, [url for url, _ in requests])


if __name__ == "__main__":
    unittest.main()
