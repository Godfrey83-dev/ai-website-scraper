from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import trafilatura
import re

EMAIL_RE = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"

UK_PHONE_PATTERNS = [
    r"\+44\s?\d{2,4}\s?\d{3,4}\s?\d{3,4}",
    r"\(?0\d{2,4}\)?\s?\d{3,4}\s?\d{3,4}",
]

BAD_PHONE_SNIPPETS = [
    "2016-2026",
    "2025-2026",
    "2026",
    "2025",
    "2024",
    "2023",
]

BAD_LINK_KEYWORDS = [
    "/search",
    "/basket",
    "/cart",
    "/checkout",
    "/login",
    "/signup",
    "/register",
    "/account",
    "/wp-admin",
    "/wp-login",
    "facebook.com/sharer",
    "linkedin.com/share",
    "wa.me/?text=",
    "twitter.com/intent",
    "mailto:",
    "tel:",
    "javascript:",
]

BAD_LINK_EXTENSIONS = (
    ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp",
    ".pdf", ".zip", ".rar", ".mp4", ".mp3", ".avi",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"
)

BAD_LINK_TEXTS = {
    "skip to content",
    "about us",
    "history",
    "our people",
    "nima volunteers",
    "patrons",
    "supporters",
    "contact us",
    "join nima",
    "become a nima patron",
    "about the imi",
    "imi summary",
    "imi – faqs",
    "imi news",
    "be an imi sponsor (financial donation)",
    "be an imi supporter (resource donation)",
    "sign up to the imi",
    "nima news and events",
    "news alerts",
    "nima in the news",
    "get nima newsletter",
    "events calendar",
    "subscribe to get nima news",
    "learning resources",
    "imi framework",
    "success stories",
    "reports",
    "videos",
    "podcasts",
    "nima networks",
    "affiliated bodies",
    "ambassadors",
    "technology group",
    "resources / downloads",
    "certification",
    "about the giig",
    "giig history",
    "giig team",
    "publications",
    "giig news",
    "contact the giig",
    "members",
    "linkedin",
    "youtube",
    "spotify",
    "instagram",
    "legal",
    "terms of use",
    "privacy & cookie policy",
    "privacy policy",
    "sign up",
}

def get_meta_content(soup, name=None, property_name=None):
    if name:
        tag = soup.find("meta", attrs={"name": name})
        if tag and tag.get("content"):
            return tag["content"].strip()

    if property_name:
        tag = soup.find("meta", attrs={"property": property_name})
        if tag and tag.get("content"):
            return tag["content"].strip()

    return ""

def extract_phone_numbers(text):
    matches = []

    for pattern in UK_PHONE_PATTERNS:
        found = re.findall(pattern, text)
        matches.extend(found)

    cleaned = []
    seen = set()

    for phone in matches:
        phone_clean = " ".join(phone.split()).strip()
        digits_only = re.sub(r"\D", "", phone_clean)

        if len(digits_only) < 10 or len(digits_only) > 13:
            continue

        if any(bad in phone_clean for bad in BAD_PHONE_SNIPPETS):
            continue

        if phone_clean not in seen:
            seen.add(phone_clean)
            cleaned.append(phone_clean)

    return cleaned

def clean_text_output(html):
    extracted = trafilatura.extract(
        html,
        include_links=True,
        include_formatting=True
    )

    if extracted:
        return extracted.strip()

    soup = BeautifulSoup(html, "lxml")
    return soup.get_text("\n", strip=True)

def extract_headings(soup, level):
    return [
        tag.get_text(" ", strip=True)
        for tag in soup.find_all(level)
        if tag.get_text(" ", strip=True)
    ]

def is_bad_link(raw_href, clean_url):
    raw_lower = raw_href.lower().strip()
    clean_lower = clean_url.lower().strip()

    if not clean_lower:
        return True

    if any(keyword in raw_lower for keyword in BAD_LINK_KEYWORDS):
        return True

    if any(keyword in clean_lower for keyword in BAD_LINK_KEYWORDS):
        return True

    if clean_lower.endswith(BAD_LINK_EXTENSIONS):
        return True

    if "/wp-content/uploads/" in clean_lower:
        return True

    return False

def is_good_link_text(text):
    if not text:
        return False

    stripped = text.strip()
    stripped_lower = stripped.lower()

    if stripped_lower in BAD_LINK_TEXTS:
        return False

    if stripped in {"", ">", ">>", "Read more"}:
        return False

    if len(stripped) > 300:
        return False

    return True

def remove_layout_sections(soup):
    soup = BeautifulSoup(str(soup), "lxml")

    for tag_name in ["header", "nav", "footer", "aside"]:
        for tag in soup.find_all(tag_name):
            tag.decompose()

    return soup

def extract_links(soup, base_url):
    links = []
    seen = set()
    base_domain = urlparse(base_url).netloc

    content_soup = remove_layout_sections(soup)

    for a in content_soup.find_all("a", href=True):
        text = a.get_text(" ", strip=True)
        raw_href = a["href"].strip()

        if not raw_href:
            continue

        full_url = urljoin(base_url, raw_href).strip()

        if not full_url.startswith(("http://", "https://")):
            continue

        parsed = urlparse(full_url)

        if not parsed.netloc:
            continue

        clean_url = parsed._replace(fragment="", query="").geturl().rstrip("/")

        if is_bad_link(raw_href, clean_url):
            continue

        if clean_url in seen:
            continue

        if not is_good_link_text(text):
            continue

        seen.add(clean_url)

        link_type = "internal" if parsed.netloc == base_domain else "external"

        links.append({
            "text": text,
            "href": clean_url,
            "type": link_type
        })

    return links

def extract_images(soup, base_url):
    images = []
    seen = set()

    content_soup = remove_layout_sections(soup)

    for img in content_soup.find_all("img", src=True):
        src = urljoin(base_url, img["src"].strip())
        alt = img.get("alt", "").strip()

        if not src or src in seen:
            continue

        seen.add(src)

        images.append({
            "src": src,
            "alt": alt
        })

    return images

def extract_data(url, html):
    soup = BeautifulSoup(html, "lxml")

    title = soup.title.string.strip() if soup.title and soup.title.string else ""

    meta_description = get_meta_content(soup, name="description")
    meta_keywords = get_meta_content(soup, name="keywords")
    og_title = get_meta_content(soup, property_name="og:title")
    og_description = get_meta_content(soup, property_name="og:description")

    h1 = extract_headings(soup, "h1")
    h2 = extract_headings(soup, "h2")
    h3 = extract_headings(soup, "h3")

    raw_text = soup.get_text("\n", strip=True)
    clean_text = clean_text_output(html)

    emails = sorted(set(re.findall(EMAIL_RE, raw_text)))
    phones = extract_phone_numbers(raw_text)

    links = extract_links(soup, url)
    images = extract_images(soup, url)

    return {
        "url": url,
        "title": title,
        "meta_description": meta_description,
        "meta_keywords": meta_keywords,
        "og_title": og_title,
        "og_description": og_description,
        "h1": h1,
        "h2": h2,
        "h3": h3,
        "emails": emails,
        "phones": phones,
        "text": clean_text[:10000],
        "links": links[:200],
        "images": images[:50]
    }