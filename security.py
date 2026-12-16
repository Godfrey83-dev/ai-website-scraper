import ipaddress
import socket
from urllib.parse import urljoin, urlsplit, urlunsplit

import requests


USER_AGENT = "WebsiteContentExtractor/1.0 (authorised research crawler)"
MAX_RESPONSE_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 5
REQUEST_TIMEOUT = (5, 15)
REDIRECT_CODES = {301, 302, 303, 307, 308}


class UnsafeURLError(ValueError):
    """Raised when a URL does not meet the application's network access policy."""


def validate_public_url(url, resolver=None):
    """Allow HTTP(S) URLs only when every resolved address is globally routable."""
    try:
        parsed = urlsplit(url)
        scheme = parsed.scheme.lower()
        if scheme not in {"http", "https"}:
            raise UnsafeURLError("Only HTTP and HTTPS URLs are allowed.")
        if not parsed.hostname or parsed.username or parsed.password:
            raise UnsafeURLError("The URL must contain a hostname and no embedded credentials.")

        expected_port = 80 if scheme == "http" else 443
        if parsed.port is not None and parsed.port != expected_port:
            raise UnsafeURLError("Only the standard port for the selected scheme is allowed.")

        hostname = parsed.hostname.rstrip(".").lower()
        if hostname == "localhost" or hostname.endswith(".localhost") or hostname.endswith(".local"):
            raise UnsafeURLError("Local network destinations are not allowed.")

        try:
            literal_ip = ipaddress.ip_address(hostname)
            addresses = [literal_ip]
        except ValueError:
            lookup = resolver or socket.getaddrinfo
            records = lookup(hostname, expected_port, type=socket.SOCK_STREAM)
            addresses = [ipaddress.ip_address(record[4][0]) for record in records]

        if not addresses:
            raise UnsafeURLError("The hostname did not resolve to an IP address.")
        if any(not address.is_global for address in addresses):
            raise UnsafeURLError("The URL resolves to a non-public network address.")

        return urlunsplit((scheme, parsed.netloc, parsed.path or "/", parsed.query, ""))
    except UnsafeURLError:
        raise
    except (ValueError, OSError, socket.gaierror) as exc:
        raise UnsafeURLError("The URL is invalid or its hostname could not be safely resolved.") from exc


def fetch_public_html(url, session=None, max_bytes=MAX_RESPONSE_BYTES, max_redirects=MAX_REDIRECTS):
    """Fetch HTML with redirect-by-redirect URL checks and a strict response-size cap."""
    owns_session = session is None
    client = session if session is not None else requests.Session()

    try:
        current_url = validate_public_url(url)

        for _ in range(max_redirects + 1):
            response = client.get(
                current_url,
                headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"},
                timeout=REQUEST_TIMEOUT,
                allow_redirects=False,
                stream=True,
            )

            if response.status_code in REDIRECT_CODES:
                location = response.headers.get("Location")
                response.close()
                if not location:
                    raise requests.RequestException("The server returned a redirect without a destination.")
                current_url = validate_public_url(urljoin(current_url, location))
                continue

            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "").lower()
            if content_type and not ("text/html" in content_type or "application/xhtml+xml" in content_type):
                response.close()
                raise requests.RequestException("The URL did not return an HTML document.")

            declared_length = response.headers.get("Content-Length")
            if declared_length:
                try:
                    if int(declared_length) > max_bytes:
                        response.close()
                        raise requests.RequestException("The page exceeds the maximum allowed response size.")
                except ValueError:
                    response.close()
                    raise requests.RequestException("The server returned an invalid content length.")

            chunks = []
            total = 0
            try:
                for chunk in response.iter_content(chunk_size=65536):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > max_bytes:
                        raise requests.RequestException("The page exceeds the maximum allowed response size.")
                    chunks.append(chunk)
            finally:
                response.close()

            payload = b"".join(chunks)
            content_type_header = response.headers.get("Content-Type", "")
            declared_charset = None
            for part in content_type_header.split(";")[1:]:
                key, separator, value = part.strip().partition("=")
                if separator and key.strip().lower() == "charset":
                    declared_charset = value.strip().strip('"\\'')
                    break
            if declared_charset:
                encoding = declared_charset
            else:
                try:
                    from charset_normalizer import from_bytes
                    best = from_bytes(payload).best()
                    encoding = best.encoding if best else "utf-8"
                except (ImportError, LookupError, ValueError):
                    encoding = "utf-8"
            try:
                return payload.decode(encoding or "utf-8", errors="replace")
            except LookupError:
                return payload.decode("utf-8", errors="replace")

        raise requests.TooManyRedirects("The page exceeded the redirect limit.")
    finally:
        if owns_session:
            client.close()
