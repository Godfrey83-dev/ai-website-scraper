import crawler


def test_crawl_site_follows_internal_links_within_page_limit(monkeypatch):
    monkeypatch.setattr(crawler, "validate_public_url", lambda url: url)
    monkeypatch.setattr(crawler.time, "sleep", lambda *_args: None)

    pages = {
        "https://example.test": """
            <html><body>
              <a href="/about">About</a>
              <a href="https://other.test/outside">Outside</a>
            </body></html>
        """,
        "https://example.test/about": """
            <html><body><a href="/contact">Contact</a></body></html>
        """,
        "https://example.test/contact": "<html><body>Contact page</body></html>",
    }
    requested = []

    def fake_fetch(url):
        requested.append(url)
        return pages[url]

    result = crawler.crawl_site(
        "https://example.test/",
        max_pages=2,
        fetch_function=fake_fetch,
    )

    assert [url for url, _html in result] == [
        "https://example.test",
        "https://example.test/about",
    ]
    assert requested == [url for url, _html in result]
    assert all("other.test" not in url for url in requested)


def test_crawl_site_clamps_page_limit(monkeypatch):
    monkeypatch.setattr(crawler, "validate_public_url", lambda url: url)
    monkeypatch.setattr(crawler, "MAX_CRAWL_PAGES", 2)
    monkeypatch.setattr(crawler.time, "sleep", lambda *_args: None)

    def fake_fetch(url):
        if url == "https://example.test":
            return '<a href="/next">Next</a>'
        if url == "https://example.test/next":
            return '<a href="/last">Last</a>'
        return "<p>Last page</p>"

    result = crawler.crawl_site(
        "https://example.test",
        max_pages=100,
        fetch_function=fake_fetch,
    )

    assert len(result) == 2
    assert [url for url, _html in result] == [
        "https://example.test",
        "https://example.test/next",
    ]
