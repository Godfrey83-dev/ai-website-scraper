from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

BLOCKED_KEYWORDS = [
    "search",
    "filter",
    "sort",
    "login",
    "signup",
    "register",
    "cart",
    "checkout",
    "account",
    "wp-admin",
    "wp-login"
]

BLOCKED_EXTENSIONS = (
    ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp",
    ".pdf", ".zip", ".rar", ".mp4", ".mp3", ".avi",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"
)

def fetch_html(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()
    return response.text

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

    parsed = urlparse(href)

    if parsed.scheme not in ("http", "https"):
        return False

    if parsed.netloc != base_domain:
        return False

    return True

def normalise_url(url):
    parsed = urlparse(url)
    clean = parsed._replace(fragment="", query="")
    final_url = clean.geturl().rstrip("/")
    return final_url

def get_links(base_url, html):
    soup = BeautifulSoup(html, "lxml")
    links = set()
    base_domain = urlparse(base_url).netloc

    for a in soup.find_all("a", href=True):
        full_url = urljoin(base_url, a["href"])
        full_url = normalise_url(full_url)

        if is_valid_internal_link(base_domain, full_url):
            links.add(full_url)

    return links

def crawl_site(start_url, max_pages=20, fetch_function=None):
    start_url = normalise_url(start_url)

    visited = set()
    queue = [start_url]
    pages = []

    while queue and len(visited) < max_pages:
        url = queue.pop(0)

        if url in visited:
            continue

        try:
            html = fetch_function(url) if fetch_function else fetch_html(url)
            visited.add(url)
            pages.append((url, html))

            new_links = get_links(url, html)

            for link in new_links:
                if link not in visited and link not in queue:
                    queue.append(link)

        except Exception as e:
            print(f"Failed: {url} -> {e}")

    return pages