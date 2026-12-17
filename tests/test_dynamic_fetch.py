import dynamic_fetch


class FakeRoute:
    def __init__(self, url):
        self.request = type("Request", (), {"url": url})()
        self.continued = False
        self.aborted = False

    def continue_(self):
        self.continued = True

    def abort(self):
        self.aborted = True


class FakePage:
    def __init__(self, content):
        self.html = content
        self.route_handler = None
        self.navigation_timeout = None
        self.goto_url = None
        self.wait_ms = None
        self.wait_until = None

    def route(self, pattern, handler):
        self.route_handler = handler

    def set_default_navigation_timeout(self, timeout):
        self.navigation_timeout = timeout

    def goto(self, url, wait_until):
        self.goto_url = url
        self.wait_until = wait_until

    def wait_for_timeout(self, wait_ms):
        self.wait_ms = wait_ms

    def wait_for_load_state(self, state, timeout):
        raise RuntimeError("Network did not become idle")

    def content(self):
        return self.html


class FakeBrowser:
    def __init__(self, page):
        self.page = page
        self.closed = False
        self.context_options = None

    def new_context(self, **kwargs):
        self.context_options = kwargs
        return type("Context", (), {"new_page": lambda _self: self.page})()

    def close(self):
        self.closed = True


class FakeChromium:
    def __init__(self, browser):
        self.browser = browser
        self.launch_options = None

    def launch(self, **kwargs):
        self.launch_options = kwargs
        return self.browser


class FakePlaywrightManager:
    def __init__(self, chromium):
        self.chromium = chromium

    def __enter__(self):
        return type("Playwright", (), {"chromium": self.chromium})()

    def __exit__(self, *_args):
        return False


def test_dynamic_fetch_renders_page_and_closes_browser(monkeypatch):
    page = FakePage("<html><body><main>Rendered content</main></body></html>")
    browser = FakeBrowser(page)
    chromium = FakeChromium(browser)
    monkeypatch.setattr(
        dynamic_fetch,
        "sync_playwright",
        lambda: FakePlaywrightManager(chromium),
    )
    monkeypatch.setattr(dynamic_fetch, "validate_public_url", lambda url: url)

    result = dynamic_fetch.fetch_dynamic_html("https://example.test", wait_ms=500)

    assert "Rendered content" in result
    assert page.goto_url == "https://example.test"
    assert page.wait_until == "domcontentloaded"
    assert page.wait_ms == 1000
    assert page.navigation_timeout == 30000
    assert browser.closed is True
    assert chromium.launch_options["headless"] is True


def test_dynamic_fetch_aborts_unsafe_browser_requests(monkeypatch):
    page = FakePage("<html><body>Safe page</body></html>")
    browser = FakeBrowser(page)
    chromium = FakeChromium(browser)
    monkeypatch.setattr(
        dynamic_fetch,
        "sync_playwright",
        lambda: FakePlaywrightManager(chromium),
    )

    def validate(url):
        if "127.0.0.1" in url:
            raise ValueError("Blocked test destination")
        return url

    monkeypatch.setattr(dynamic_fetch, "validate_public_url", validate)

    dynamic_fetch.fetch_dynamic_html("https://example.test")

    safe_route = FakeRoute("https://cdn.example.test/app.js")
    page.route_handler(safe_route)
    assert safe_route.continued is True
    assert safe_route.aborted is False

    unsafe_route = FakeRoute("http://127.0.0.1/admin")
    page.route_handler(unsafe_route)
    assert unsafe_route.aborted is True
    assert unsafe_route.continued is False
    assert browser.closed is True


def test_dynamic_fetch_renders_controlled_javascript_page(monkeypatch):
    import os
    import threading
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from pathlib import Path
    from urllib.parse import urlsplit

    import pytest
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        if not os.path.exists(playwright.chromium.executable_path):
            pytest.skip("Chromium is not installed; run playwright install chromium")

    fixture_dir = Path(__file__).parent / "fixtures" / "js_site"
    handler = partial(SimpleHTTPRequestHandler, directory=str(fixture_dir))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    origin = f"http://127.0.0.1:{server.server_port}"

    def allow_only_local_fixture(url):
        parsed = urlsplit(url)
        if parsed.scheme == "http" and parsed.hostname == "127.0.0.1" and parsed.port == server.server_port:
            return url
        raise ValueError("The browser test may only access its local fixture server")

    monkeypatch.setattr(dynamic_fetch, "validate_public_url", allow_only_local_fixture)

    try:
        html = dynamic_fetch.fetch_dynamic_html(f"{origin}/index.html", wait_ms=1000)
        assert "JavaScript rendered successfully" in html
        assert "Controlled JavaScript Test Page" in html
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_static_content_quality_detects_incomplete_shells():
    assert dynamic_fetch.has_useful_static_content(
        "<html><body><main><h1>Category</h1><p>Products and descriptions.</p></main></body></html>"
    ) is False
    full_page = (
        "<html><body><main><h1>Category</h1><p>" +
        ("Product description. " * 30) +
        "</p><ul><li>Product A</li><li>Product B</li></ul></main></body></html>"
    )
    assert dynamic_fetch.has_useful_static_content(full_page) is True



def test_static_content_quality_detects_javascript_warning_inside_noscript():
    long_navigation = "<nav>" + ("Category link " * 100) + "</nav>"
    html = (
        "<html><body>"
        "<noscript>JavaScript seems to be disabled in your browser. "
        "For the best experience, turn on Javascript.</noscript>"
        + long_navigation
        + "<main><h1>All Scents</h1><p>New customer? Start Here.</p></main>"
        + "</body></html>"
    )
    assert dynamic_fetch.has_useful_static_content(html) is False



def test_smart_fetch_records_dynamic_fallback_and_result(monkeypatch):
    diagnostics = {}
    static_html = (
        "<html><body><noscript>JavaScript seems to be disabled in your browser.</noscript>"
        "<main><h1>Brand</h1></main></body></html>"
    )
    rendered_html = "<html><body><main><h1>Brand</h1>" + ("Product " * 100) + "</main></body></html>"
    monkeypatch.setattr(dynamic_fetch, "validate_public_url", lambda url: url)
    monkeypatch.setattr(dynamic_fetch, "fetch_static_html", lambda _url: static_html)
    monkeypatch.setattr(dynamic_fetch, "fetch_dynamic_html", lambda _url, wait_ms: rendered_html)

    result = dynamic_fetch.smart_fetch(
        "https://example.test/brand",
        use_dynamic=True,
        diagnostics=diagnostics,
    )

    assert result == rendered_html
    details = diagnostics["https://example.test/brand"]
    assert details["fetch_method"] == "playwright"
    assert "JavaScript warning" in details["fallback_reason"]
    assert details["dynamic_content_usable"] is True
    assert details["fetch_error"] == ""


def test_smart_fetch_records_when_browser_response_is_still_incomplete(monkeypatch):
    diagnostics = {}
    static_html = (
        "<html><body><noscript>JavaScript seems to be disabled in your browser.</noscript>"
        "<main><h1>Brand</h1></main></body></html>"
    )
    monkeypatch.setattr(dynamic_fetch, "validate_public_url", lambda url: url)
    monkeypatch.setattr(dynamic_fetch, "fetch_static_html", lambda _url: static_html)
    monkeypatch.setattr(dynamic_fetch, "fetch_dynamic_html", lambda _url, wait_ms: static_html)

    dynamic_fetch.smart_fetch(
        "https://example.test/brand",
        use_dynamic=True,
        diagnostics=diagnostics,
    )

    details = diagnostics["https://example.test/brand"]
    assert details["fetch_method"] == "playwright"
    assert details["dynamic_content_usable"] is False
    assert "Browser response still appears incomplete." in details["fallback_reason"]
