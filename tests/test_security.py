import ipaddress
from unittest.mock import Mock

import pytest
import requests

from security import UnsafeURLError, fetch_public_html, validate_public_url


def test_rejects_non_http_scheme():
    with pytest.raises(UnsafeURLError):
        validate_public_url("file:///etc/passwd")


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
    def public_resolver(host, port, type):
        return [(None, None, None, None, ("93.184.216.34", port))]

    assert validate_public_url("https://example.test", resolver=public_resolver) == "https://example.test/"


def test_redirect_to_private_address_is_blocked():
    response = Mock()
    response.status_code = 302
    response.headers = {"Location": "http://127.0.0.1/admin"}
    response.close = Mock()
    client = Mock()
    client.get.return_value = response

    def public_resolver(host, port, type):
        return [(None, None, None, None, ("93.184.216.34", port))]

    with pytest.raises(UnsafeURLError):
        fetch_public_html("https://example.test", session=client)
    client.get.assert_called_once()


def test_response_size_limit_is_enforced():
    response = Mock()
    response.status_code = 200
    response.headers = {"Content-Type": "text/html", "Content-Length": "20"}
    response.close = Mock()
    client = Mock()
    client.get.return_value = response

    with pytest.raises(requests.RequestException):
        fetch_public_html(
            "https://example.test",
            session=client,
            max_bytes=10
        )


def test_redirect_limit_is_enforced():
    response = Mock()
    response.status_code = 302
    response.headers = {"Location": "/next"}
    response.close = Mock()
    client = Mock()
    client.get.return_value = response

    with pytest.raises(requests.TooManyRedirects):
        fetch_public_html(
            "https://example.test",
            session=client,
            max_redirects=0
        )
