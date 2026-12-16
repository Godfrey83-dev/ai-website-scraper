import pytest
import requests

from security import UnsafeURLError, fetch_public_html, validate_public_url


def public_dns(host, port, type):
    return [(None, None, None, None, ("93.184.216.34", port))]


def test_rejects_non_http_scheme():
    with pytest.raises(UnsafeURLError):
        validate_public_url("file:///etc/passwd")


@pytest.mark.parametrize("url", [
    "http://example.test:443/",
    "https://example.test:80/",
])
def test_rejects_port_mismatched_with_scheme(url):
    with pytest.raises(UnsafeURLError):
        validate_public_url(url, resolver=public_dns)


def test_rejects_localhost():
    with pytest.raises(UnsafeURLError):
        validate_public_url("http://localhost/admin")


def test_rejects_private_ip_literal():
    with pytest.raises(UnsafeURLError):
        validate_public_url("http://127.0.0.1/")


def test_rejects_hostname_with_private_dns_answer():
    def private_resolver(host, port, type):
        return [(None, None, None, None, ("10.0.0.8", port))]

    with pytest.raises(UnsafeURLError):
        validate_public_url("https://example.test", resolver=private_resolver)


def test_accepts_public_dns_answer():
    assert validate_public_url("https://example.test", resolver=public_dns) == "https://example.test/"


def test_redirect_to_private_address_is_blocked(monkeypatch):
    monkeypatch.setattr("security.socket.getaddrinfo", public_dns)

    class RedirectResponse:
        status_code = 302
        headers = {"Location": "http://127.0.0.1/admin"}

        def close(self):
            pass

    class Client:
        calls = 0

        def get(self, *args, **kwargs):
            self.calls += 1
            return RedirectResponse()

    client = Client()
    with pytest.raises(UnsafeURLError):
        fetch_public_html("https://example.test", session=client)
    assert client.calls == 1


def test_response_size_limit_is_enforced(monkeypatch):
    monkeypatch.setattr("security.socket.getaddrinfo", public_dns)

    class LargeResponse:
        status_code = 200
        headers = {"Content-Type": "text/html", "Content-Length": "20"}
        encoding = "utf-8"

        def close(self):
            pass

        def raise_for_status(self):
            pass

    class Client:
        def get(self, *args, **kwargs):
            return LargeResponse()

    with pytest.raises(requests.RequestException):
        fetch_public_html("https://example.test", session=Client(), max_bytes=10)


def test_redirect_limit_is_enforced(monkeypatch):
    monkeypatch.setattr("security.socket.getaddrinfo", public_dns)

    class RedirectResponse:
        status_code = 302
        headers = {"Location": "/next"}

        def close(self):
            pass

    class Client:
        def get(self, *args, **kwargs):
            return RedirectResponse()

    with pytest.raises(requests.TooManyRedirects):
        fetch_public_html("https://example.test", session=Client(), max_redirects=0)


def test_decodes_utf8_when_server_does_not_declare_charset(monkeypatch):
    monkeypatch.setattr("security.socket.getaddrinfo", public_dns)

    class Utf8Response:
        status_code = 200
        headers = {"Content-Type": "text/html"}
        encoding = "ISO-8859-1"

        def close(self):
            pass

        def raise_for_status(self):
            pass

        def iter_content(self, chunk_size):
            yield "Café – fragrance".encode("utf-8")

    class Client:
        def get(self, *args, **kwargs):
            return Utf8Response()

    result = fetch_public_html("https://example.test", session=Client())
    assert "Café – fragrance" in result
