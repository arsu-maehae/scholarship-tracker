"""A fake DNS and HTTPS layer, so pipeline tests never touch the network."""
from contextlib import contextmanager
from email.message import Message
import io
from unittest.mock import patch

from pipeline import official_page

PUBLIC = "93.184.216.34"


class Response:
    def __init__(self, status=200, body=b"", content_type="text/html; charset=utf-8", headers=None, missing=0):
        self.status = status
        self.stream = io.BytesIO(body)
        self.headers = Message()
        if content_type:
            self.headers["Content-Type"] = content_type
        for name, value in (headers or {}).items():
            self.headers[name] = value
        # http.client leaves the number of unread bytes here after a cut-off reply.
        self.length = missing

    def read1(self, size):
        return self.stream.read(size)


def redirect(location, status=302):
    return Response(status, headers={"Location": location})


@contextmanager
def web(pages, dns=None):
    """pages maps URL -> Response factory, Response or exception; other URLs are 404.

    Yields the list of requests made, as (url, headers). Its limits attribute maps
    each url to the (connect, read) timeouts it was given.
    """
    dns = dns or {}

    class Requests(list):
        limits = None

    requests = Requests()
    requests.limits = {}

    class Connection:
        sock = None

        def __init__(self, hostname, addresses, deadline, connect_timeout=None, read_timeout=None):
            self.host = hostname
            self.given = (connect_timeout, read_timeout)

        def request(self, method, path, headers):
            self.url = f"https://{self.host}{path}"
            requests.append((self.url, headers))
            requests.limits[self.url] = self.given

        def getresponse(self):
            answer = pages.get(self.url, Response(404))
            if callable(answer):
                answer = answer()
            if isinstance(answer, BaseException):
                raise answer
            answer.stream.seek(0)
            return answer

        def close(self):
            pass

    def getaddrinfo(host, port, **_):
        return [(None, None, None, None, (address, port)) for address in dns.get(host, [PUBLIC])]

    def no_network(*_, **__):
        raise AssertionError("A test tried to open a real connection")

    with patch.object(official_page, "PinnedHTTPS", Connection), \
            patch.object(official_page.socket, "getaddrinfo", getaddrinfo), \
            patch.object(official_page.socket, "create_connection", no_network):
        yield requests
