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
            raise dynamic_fetch.ValueError("Blocked test destination")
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
