import requests
from playwright.sync_api import sync_playwright

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

def fetch_static_html(url):
    response = requests.get(url, headers=DEFAULT_HEADERS, timeout=20)
    response.raise_for_status()
    return response.text

def fetch_dynamic_html(url, wait_ms=3000):
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )

        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(wait_ms)

        try:
            page.wait_for_load_state("networkidle", timeout=10000)
        except Exception:
            pass

        html = page.content()
        browser.close()
        return html

def smart_fetch(url, use_dynamic=False, wait_ms=3000):
    """
    If use_dynamic is False:
        use normal requests only

    If use_dynamic is True:
        try static first, then fall back to Playwright if page looks too thin
    """
    if not use_dynamic:
        return fetch_static_html(url)

    try:
        html = fetch_static_html(url)

        # If page is too small or looks suspiciously empty, fall back to browser rendering
        if len(html.strip()) < 2000:
            return fetch_dynamic_html(url, wait_ms=wait_ms)

        return html

    except Exception:
        return fetch_dynamic_html(url, wait_ms=wait_ms)