"""Safely fetch public HTTPS scholarship pages.

Ported from the restart worktree (caec967). Each host is resolved and checked here,
and the connection goes to a checked address, so a DNS answer cannot change between
the check and the request. Every redirect is checked the same way.
"""
from contextlib import nullcontext
from dataclasses import dataclass
import http.client
import ipaddress
import queue
import socket
import ssl
import threading
import time
from urllib.parse import quote, urljoin, urlsplit, urlunsplit
import zlib

USER_AGENT = "ScholarshipTracker/1.0 (+https://github.com/arsu-maehae/scholarship-tracker)"
MAX_BYTES = 5 * 1024 * 1024  # hard cap on any response
TOO_LARGE = f"The page exceeds the {MAX_BYTES // (1024 * 1024)} MB size limit."
MAX_REDIRECTS = 3
TOTAL_TIMEOUT = 15
CONNECT_TIMEOUT = 5  # per address, so one dead address cannot use the whole budget
READ_TIMEOUT = 8
# Characters left as they are when a path or query is percent-encoded.
URL_SAFE = "/%:@!$&'()*+,;=-._~?"


class FetchError(Exception):
    """A page that was not retrieved, with whatever the server did tell us."""

    def __init__(self, message, *, status=None, final_url=None, content_type=None, timed_out=False):
        super().__init__(message)
        self.timed_out = timed_out
        self.status = status
        self.final_url = final_url
        self.content_type = content_type


@dataclass
class Page:
    status: int
    final_url: str
    content_type: str
    charset: str | None
    body: bytes


def normalize_public_https_url(value):
    if not isinstance(value, str) or not value or len(value) > 2048 or any(c.isspace() or ord(c) < 32 for c in value):
        raise FetchError("Enter a valid public HTTPS URL.")
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        if parsed.scheme.lower() != "https" or not host or parsed.username is not None or parsed.password is not None or parsed.port not in (None, 443):
            raise ValueError()
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            host = host.encode("idna").decode("ascii").lower().rstrip(".")
            if len(host) > 253 or "." not in host or host.endswith((".local", ".localhost", ".internal")):
                raise ValueError()
        else:
            if not is_public(address):
                raise ValueError()
            host = address.compressed
            if address.version == 6:
                host = "[" + host + "]"
        # Percent-encode non-ASCII (for example Thai) paths; existing escapes stay.
        path = quote(parsed.path or "/", safe=URL_SAFE)
        return urlunsplit(("https", host, path, quote(parsed.query, safe=URL_SAFE), ""))
    except (ValueError, UnicodeError):
        raise FetchError("Enter a public HTTPS URL without credentials or a custom port.") from None


def is_public(address):
    """True only for an ordinary public unicast address."""
    ip = ipaddress.ip_address(address)
    # An IPv6 address can carry an IPv4 destination; that one must be public too.
    for inner in (getattr(ip, "ipv4_mapped", None), getattr(ip, "sixtofour", None)):
        if inner is not None and not is_public(inner):
            return False
    return (ip.is_global and not ip.is_multicast and not ip.is_reserved
            and not getattr(ip, "is_site_local", False))


def resolve_public(host):
    """Every address of the host, IPv4 first; refuse the host if any is not public."""
    result = queue.Queue(maxsize=1)

    def resolve():
        try:
            result.put(socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM))
        except (OSError, UnicodeError):
            result.put(None)

    threading.Thread(target=resolve, daemon=True).start()
    try:
        entries = result.get(timeout=4)
    except queue.Empty:
        raise FetchError("DNS lookup timed out.", timed_out=True) from None
    if not entries:
        raise FetchError("Could not resolve the host.")
    addresses = list(dict.fromkeys(entry[4][0] for entry in entries))
    if not all(is_public(address) for address in addresses):
        raise FetchError("The host resolved to a non-public address.")
    # Stable sort: the resolver's order is kept within each family. IPv4 goes first
    # because some networks, GitHub-hosted runners among them, have no IPv6 route.
    return sorted(addresses, key=lambda address: ipaddress.ip_address(address).version)


class PinnedHTTPS(http.client.HTTPSConnection):
    """HTTPS to already-checked addresses, trying each until one connects."""

    def __init__(self, hostname, addresses, deadline, connect_timeout=CONNECT_TIMEOUT, read_timeout=READ_TIMEOUT):
        self.tls = ssl.create_default_context()
        super().__init__(hostname, 443, timeout=read_timeout, context=self.tls)
        self.addresses = addresses
        self.deadline = deadline
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout

    def connect(self):
        failure = TimeoutError("no time left to connect")
        for address in self.addresses:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                break
            try:
                raw = socket.create_connection((address, 443), min(self.connect_timeout, remaining))
                try:
                    # The certificate is still checked against the host name.
                    self.sock = self.tls.wrap_socket(raw, server_hostname=self.host)
                except BaseException:
                    raw.close()
                    raise
                self.sock.settimeout(min(self.read_timeout, remaining))
                return
            except OSError as error:
                failure = error
        raise failure


def _inflate(data, window_bits):
    """Decompress one whole stream, never producing more than the size limit."""
    decoder = zlib.decompressobj(window_bits)
    body = decoder.decompress(data, MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise FetchError(TOO_LARGE)
    # A cut-off stream, or anything after its end, is not a whole page.
    if not decoder.eof or decoder.unused_data:
        raise zlib.error("incomplete or trailing data")
    return body


def decompress(data, encoding):
    """Undo gzip or deflate. The limit applies to the result as well as the download."""
    if encoding in ("", "identity"):
        return data
    try:
        if encoding in ("gzip", "x-gzip"):
            return _inflate(data, 16 + zlib.MAX_WBITS)
        if encoding == "deflate":
            try:
                return _inflate(data, zlib.MAX_WBITS)
            except zlib.error:
                return _inflate(data, -zlib.MAX_WBITS)  # some servers leave the zlib wrapper out
    except zlib.error:
        raise FetchError("The compressed response is damaged or incomplete.") from None
    raise FetchError("Unsupported content encoding.")


def _read_body(response, connection, deadline, read_timeout):
    # Identity is what we ask for; some servers compress anyway.
    encoding = ", ".join(response.headers.get_all("Content-Encoding", [])).strip().lower()
    if encoding not in ("", "identity", "gzip", "x-gzip", "deflate"):
        raise FetchError("Unsupported content encoding.")
    content_length = response.headers.get("Content-Length")
    try:
        if content_length and int(content_length) > MAX_BYTES:
            raise FetchError(TOO_LARGE)
    except ValueError:
        raise FetchError("The server sent an invalid content length.") from None
    chunks, size = [], 0
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise FetchError("The fetch timed out.", timed_out=True)
        if connection.sock is not None:
            connection.sock.settimeout(min(read_timeout, remaining))
        chunk = response.read1(min(8192, MAX_BYTES + 1 - size))
        if not chunk:
            break
        chunks.append(chunk)
        size += len(chunk)
        if size > MAX_BYTES:
            raise FetchError(TOO_LARGE)
    # A cut-off page must not be stored, or it would look like a page that changed.
    if getattr(response, "length", None):
        raise FetchError("The connection closed before the whole page arrived.")
    return decompress(b"".join(chunks), encoding)


def fetch(url, *, accept=("text/html",), gate=lambda _: nullcontext(), timeout=None):
    """GET one page. accept=None allows any content type.

    gate(url) wraps every request, redirects included; it may wait or raise
    FetchError. Time spent entering the gate does not count against the timeout.
    timeout, in seconds, replaces the usual total and read limits and allows a
    slower connection.
    """
    read_timeout = timeout or READ_TIMEOUT
    deadline = time.monotonic() + (timeout or TOTAL_TIMEOUT)
    current = normalize_public_https_url(url)
    visited = set()
    for redirect_count in range(MAX_REDIRECTS + 1):
        if current in visited:
            raise FetchError("Redirect loop.", final_url=current)
        visited.add(current)
        parsed = urlsplit(current)
        status = content_type = None
        waiting_since = time.monotonic()
        try:
            with gate(current):
                deadline += time.monotonic() - waiting_since
                addresses = resolve_public(parsed.hostname)
                # Shared between the addresses, so one dead address cannot use it all.
                connect_timeout = max(CONNECT_TIMEOUT, timeout / len(addresses)) if timeout else CONNECT_TIMEOUT
                connection = PinnedHTTPS(parsed.hostname, addresses, deadline, connect_timeout, read_timeout)
                try:
                    path = parsed.path + (("?" + parsed.query) if parsed.query else "")
                    connection.request("GET", path, headers={
                        "Accept": ", ".join(accept) if accept else "*/*",
                        "Accept-Encoding": "identity",
                        "User-Agent": USER_AGENT,
                    })
                    response = connection.getresponse()
                    status = response.status
                    content_type = response.headers.get_content_type()
                    if status in (301, 302, 303, 307, 308):
                        location = response.headers.get("Location")
                        if not location:
                            raise FetchError("Redirect without a destination.")
                        if redirect_count == MAX_REDIRECTS:
                            raise FetchError("Too many redirects.")
                        current = normalize_public_https_url(urljoin(current, location))
                        continue
                    if status != 200:
                        raise FetchError(f"HTTP {status}.")
                    if accept and content_type not in accept:
                        raise FetchError(f"Unsupported content type: {content_type}.")
                    body = _read_body(response, connection, deadline, read_timeout)
                    return Page(status, current, content_type, response.headers.get_content_charset(), body)
                finally:
                    connection.close()
        except FetchError as error:
            error.status = error.status or status
            error.final_url = error.final_url or current
            error.content_type = error.content_type or content_type
            raise
        except (OSError, ValueError, LookupError, http.client.HTTPException) as error:
            raise FetchError(f"Could not retrieve the page ({type(error).__name__}).", status=status,
                             final_url=current, content_type=content_type,
                             timed_out=isinstance(error, TimeoutError)) from None
    raise FetchError("Too many redirects.", final_url=current)
