import streamlit as st

from crawler import crawl_site
from extractor import extract_data
from exporter import to_json, to_csv_bytes, to_markdown
from dynamic_fetch import smart_fetch

st.set_page_config(page_title="AI Website Scraper", layout="wide")

st.title("AI Website Scraper")
st.write("Scrape static or dynamic websites and download structured data.")

website_url = st.text_input("Website URL", placeholder="https://example.com")
max_pages = st.slider("Maximum pages to scrape", min_value=1, max_value=50, value=10)

st.subheader("Scraping options")
use_dynamic = st.checkbox("Use dynamic scraping for JavaScript-heavy websites", value=False)
wait_ms = st.slider("Dynamic page wait time (milliseconds)", min_value=1000, max_value=10000, value=3000, step=500)

start_scrape = st.button("Start Scraping")

if start_scrape:
    if not website_url.strip():
        st.error("Please enter a website URL.")
    else:
        try:
            fetch_diagnostics = {}
            with st.spinner("Scraping website..."):
                pages = crawl_site(
                    website_url.strip(),
                    max_pages=max_pages,
                    fetch_function=lambda url: smart_fetch(
                        url,
                        use_dynamic=use_dynamic,
                        wait_ms=wait_ms,
                        diagnostics=fetch_diagnostics
                    )
                )

            results = []

            if len(pages) == 0:
                st.warning("No pages were found or scraped.")
            else:
                progress = st.progress(0, text="Processing pages...")

                for i, (url, html) in enumerate(pages):
                    try:
                        data = extract_data(url, html)
                        data.update(fetch_diagnostics.get(url, {}))
                        results.append(data)
                    except Exception as e:
                        results.append({
                            "url": url,
                            "title": "",
                            "meta_description": "",
                            "meta_keywords": "",
                            "og_title": "",
                            "og_description": "",
                            "h1": [],
                            "h2": [],
                            "h3": [],
                            "emails": [],
                            "phones": [],
                            "text": f"Extraction error: {e}",
                            "links": [],
                            "images": []
                        })

                    progress.progress(
                        (i + 1) / len(pages),
                        text=f"Processing page {i + 1} of {len(pages)}"
                    )

                progress.empty()

                st.success(f"Done. Scraped {len(results)} pages.")

                st.subheader("Preview (first few pages)")
                for page in results[:5]:
                    with st.expander(page["url"]):
                        st.write("**Title:**", page.get("title", ""))
                        st.write("**Meta Description:**", page.get("meta_description", ""))
                        st.write("**H1:**", page.get("h1", []))
                        st.write("**H2:**", page.get("h2", []))
                        st.write("**Emails:**", page.get("emails", []))
                        st.write("**Phones:**", page.get("phones", []))
                        st.write("**Fetch method:**", page.get("fetch_method", "unknown"))
                        st.write("**Fallback reason:**", page.get("fallback_reason", ""))
                        st.write("**Dynamic content check passed:**", page.get("dynamic_content_usable", "Not applicable"))
                        if page.get("fetch_error"):
                            st.warning(page["fetch_error"])
                        st.write("**Text truncated at 10,000 characters:**", page.get("text_truncated", False))
                        st.write("**Links found:**", len(page.get("links", [])))
                        st.write("**Images found:**", len(page.get("images", [])))
                        st.text_area(
                            "Text Preview",
                            page.get("text", "")[:2500],
                            height=200,
                            key=f"text_{page['url']}"
                        )

                json_output = to_json(results)
                csv_output = to_csv_bytes(results)
                markdown_output = to_markdown(results)

                st.subheader("Download Results")

                st.download_button(
                    label="Download JSON",
                    data=json_output,
                    file_name="scraped_data.json",
                    mime="application/json"
                )

                st.download_button(
                    label="Download CSV",
                    data=csv_output,
                    file_name="scraped_data.csv",
                    mime="text/csv"
                )

                st.download_button(
                    label="Download Markdown",
                    data=markdown_output,
                    file_name="scraped_data.md",
                    mime="text/markdown"
                )

        except Exception as e:
            st.error(f"Scraping failed: {e}")
            st.info("If dynamic scraping is turned on, try turning it off first. If it is off, try a smaller page limit like 5.")