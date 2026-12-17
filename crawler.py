from urllib.parse import urljoin, urlparse
from collections import deque
import time

from bs4 import BeautifulSoup

from security import fetch_public_html, validate_public_url

BLOCKED_KEYWORDS = [
    "search", "filter", "sort", "login", "signup", "register",
    "cart", "checkout", "account", "wp-admin", "wp-login"
]

BLOCKED_EXTENSIONS = (
    ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp",
    ".pdf", ".zip", ".rar", ".mp4", ".mp3", ".avi",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"
)

MAX_CRAWL_PAGES = 50
MAX_LINKS_PER_PAGE = 200
MAX_QUEUED_URLS = 1000
REQUEST_DELAY_SECONDS = 0.5


def fetch_html(url):
    return fetch_public_html(url)


def is_valid_internal_link(base_domain, href):
    if not href:
        return False

    href_lower = href.lower()
    if href_lower.startswith(("mailto:", "tel:", "javascript:")):
        return False
    if any(keyword in href_lower for keyword in BLOCKED_KEYWORDS):
        return False
    if href_lower.endswith(BLOCKED_EXTENSIONS):
        return False

    try:
        safe_url = validate_public_url(href)
    except ValueError:
        return False

    return urlparse(safe_url).netloc.lower() == base_domain.lower()


def normalise_url(url):
    parsed = urlparse(url)
    clean = parsed._replace(fragment="", query="")
    return clean.geturl().rstrip("/")


def get_links(base_url, html):
    soup = BeautifulSoup(html, "lxml")
    links = set()
    base_domain = urlparse(base_url).netloc

    for anchor in soup.find_all("a", href=True):
        full_url = normalise_url(urljoin(base_url, anchor["href"]))
        if is_valid_internal_link(base_domain, full_url):
            links.add(full_url)

    return links


def crawl_site(start_url, max_pages=20, fetch_function=None):
    start_url = normalise_url(validate_public_url(start_url))
    try:
        page_limit = max(1, min(int(max_pages), MAX_CRAWL_PAGES))
    except (TypeError, ValueError):
        page_limit = 1

    visited = set()
    queue = deque([start_url])
    pages = []

    while queue and len(pages) < page_limit:
        url = queue.popleft()
        if url in visited:
            continue

        visited.add(url)
        try:
            html = fetch_function(url) if fetch_function else fetch_html(url)
            pages.append((url, html))

            discovered = get_links(url, html)
            for link in list(discovered)[:MAX_LINKS_PER_PAGE]:
                if link not in visited and link not in queue and len(queue) < MAX_QUEUED_URLS:
                    queue.append(link)

            if queue and len(pages) < page_limit:
                time.sleep(REQUEST_DELAY_SECONDS)
        except Exception as exc:
            print(f"Failed to retrieve {url}: {exc}")

    return pages
