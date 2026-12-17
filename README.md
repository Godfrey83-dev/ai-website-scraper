# Website Intelligence & Content Extraction

A Streamlit application for crawling a website and extracting structured page information into JSON, CSV and Markdown files.

## Features

- Crawl internal pages up to a user-selected page limit.
- Retrieve standard HTML with Requests.
- Optionally use Playwright to render JavaScript-heavy pages.
- Extract page titles, metadata, headings, readable text, email addresses, phone numbers, links and images.
- Detect incomplete static page shells and use the browser-rendering path when dynamic scraping is enabled.
- Read contact details from page text, `mailto:` / `tel:` links and Schema.org JSON-LD where available.
- Report when extracted page text exceeds the current 10,000-character output limit.
- Preview extracted content and export results.

## Project structure

- `app.py` — Streamlit user interface and workflow orchestration.
- `crawler.py` — internal-link discovery and crawl queue.
- `dynamic_fetch.py` — static and browser-based page retrieval.
- `extractor.py` — content and metadata extraction.
- `exporter.py` — JSON, CSV and Markdown output.
- `tests/` — automated tests.

## Run locally

Use Python 3.11 or a compatible version supported by the installed dependencies.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
playwright install chromium
streamlit run app.py
```

## Run tests

```bash
python -m pip install pytest
pytest -q
```

## Responsible use and security

Use this application only on websites you own or are authorised to inspect, and respect the site's terms and applicable crawling rules.

The application now rejects non-HTTP(S) URLs, embedded credentials, non-standard ports, localhost and non-public IP destinations; checks redirect destinations; caps HTML response sizes; limits crawl size; and applies URL checks to browser requests. These controls are useful safeguards, but DNS is validated before the HTTP or browser connection rather than pinned to the validated IP address. DNS rebinding and browser/network-layer edge cases therefore remain possible. Run the application in a restricted environment with outbound network controls, and do not expose it as an unrestricted public URL-fetching service. Rate limiting and additional operational controls should be added before production use.

Extracted website content is untrusted input. Review exported data before opening it in spreadsheet software or using it in another system. CSV output prefixes formula-like text values to reduce spreadsheet formula-injection risk.

## Current scope

The application extracts website content; it does not run an LLM or generate AI analysis at runtime. AI coding assistance was used during development.

## Licence

No licence has been added yet. All rights are reserved unless and until a licence is published.
