from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

from security import USER_AGENT, validate_public_url, fetch_public_html


BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


def fetch_static_html(url):
    return fetch_public_html(url)


def fetch_dynamic_html(url, wait_ms=3000):
    start_url = validate_public_url(url)
    safe_wait = max(1000, min(int(wait_ms), 10000))

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"]
        )
        try:
            context = browser.new_context(user_agent=BROWSER_USER_AGENT)
            page = context.new_page()

            def guard_request(route):
                try:
                    validate_public_url(route.request.url)
                    route.continue_()
                except ValueError:
                    route.abort()

            page.route("**/*", guard_request)
            page.set_default_navigation_timeout(30000)
            page.goto(start_url, wait_until="domcontentloaded")
            page.wait_for_timeout(safe_wait)

            try:
                page.wait_for_load_state("networkidle", timeout=5000)
            except Exception:
                pass

            return page.content()
        finally:
            browser.close()


def has_useful_static_content(html):
    """Check whether a static response contains useful page content."""
    soup = BeautifulSoup(html, "lxml")
    # A <noscript> warning is evidence that the static response is not usable.
    # Inspect it before removing non-content elements from the page.
    raw_visible_text = " ".join(soup.stripped_strings).lower()
    blocked_messages = (
        "javascript seems to be disabled",
        "please enable javascript",
        "enable javascript to continue",
        "you need to enable javascript",
        "this site requires javascript",
    )
    if not raw_visible_text or any(message in raw_visible_text for message in blocked_messages):
        return False

    for node in soup(["script", "style", "noscript", "svg"]):
        node.decompose()
    main = soup.find(["main", "article"]) or soup.body or soup
    main_text = " ".join(main.stripped_strings)
    meaningful_nodes = main.find_all(["h1", "h2", "h3", "p", "li", "article", "section"])
    return len(main_text) >= 250 and (len(meaningful_nodes) >= 2 or len(main_text) >= 700)


def smart_fetch(url, use_dynamic=False, wait_ms=3000, diagnostics=None):
    """Fetch a page and optionally record which path was used and its result."""
    safe_url = validate_public_url(url)
    details = {
        "fetch_method": "static",
        "fallback_reason": "",
        "dynamic_content_usable": None,
        "fetch_error": "",
    }

    if not use_dynamic:
        html = fetch_static_html(safe_url)
        if diagnostics is not None:
            diagnostics[safe_url] = details
        return html

    try:
        html = fetch_static_html(safe_url)
        if has_useful_static_content(html):
            details["fallback_reason"] = "Static response passed the content check."
            if diagnostics is not None:
                diagnostics[safe_url] = details
            return html
        details["fallback_reason"] = "Static response appeared incomplete or contained a JavaScript warning."
    except Exception as exc:
        details["fallback_reason"] = "Static request failed; browser fallback was attempted."
        details["fetch_error"] = f"Static fetch: {type(exc).__name__}: {exc}"

    details["fetch_method"] = "playwright"
    try:
        html = fetch_dynamic_html(safe_url, wait_ms=wait_ms)
        details["dynamic_content_usable"] = has_useful_static_content(html)
        if not details["dynamic_content_usable"]:
            details["fallback_reason"] += " Browser response still appears incomplete."
        if diagnostics is not None:
            diagnostics[safe_url] = details
        return html
    except Exception as exc:
        details["fetch_error"] = f"Browser fetch: {type(exc).__name__}: {exc}"
        if diagnostics is not None:
            diagnostics[safe_url] = details
        raise
