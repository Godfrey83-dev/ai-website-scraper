from extractor import extract_data


def test_extract_data_reads_page_metadata_content_and_assets():
    html = """
    <!doctype html>
    <html>
      <head>
        <title>Example Services</title>
        <meta name="description" content="Services for local businesses">
        <meta property="og:title" content="Example Open Graph Title">
      </head>
      <body>
        <header><a href="/navigation">Navigation</a></header>
        <main>
          <h1>Welcome to Example Services</h1>
          <h2>What we do</h2>
          <p>Contact our team at hello@example.test for more information.</p>
          <a href="/services">Our services</a>
          <img src="/images/team.jpg" alt="Our team">
        </main>
        <footer><a href="/privacy">Privacy policy</a></footer>
      </body>
    </html>
    """

    result = extract_data("https://example.test/", html)

    assert result["title"] == "Example Services"
    assert result["meta_description"] == "Services for local businesses"
    assert result["og_title"] == "Example Open Graph Title"
    assert result["h1"] == ["Welcome to Example Services"]
    assert result["h2"] == ["What we do"]
    assert "hello@example.test" in result["emails"]
    assert any(link["href"] == "https://example.test/services" for link in result["links"])
    assert all("/navigation" not in link["href"] for link in result["links"])
    assert all("/privacy" not in link["href"] for link in result["links"])
    assert result["images"] == [{
        "src": "https://example.test/images/team.jpg",
        "alt": "Our team",
    }]
    assert "Contact our team" in result["text"]
