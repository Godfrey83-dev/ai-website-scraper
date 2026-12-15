# Website Intelligence & Content Extraction

A Streamlit application for crawling a website and extracting structured page information into JSON, CSV and Markdown files.

## Features

- Crawl internal pages up to a user-selected page limit.
- Retrieve standard HTML with Requests.
- Optionally use Playwright to render JavaScript-heavy pages.
- Extract page titles, metadata, headings, readable text, email addresses, phone numbers, links and images.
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

This repository is an evolving project, not a hardened public crawling service. Before using it with untrusted URLs or in a production environment, add and verify controls for private and local network destinations, DNS resolution and redirects, request and response size limits, crawl rate limits, URL normalisation, and browser network access. Do not expose it as an unrestricted public URL-fetching service.

Extracted website content is untrusted input. Review exported data before opening it in spreadsheet software or using it in another system. CSV output prefixes formula-like text values to reduce spreadsheet formula-injection risk.

## Current scope

The application extracts website content; it does not run an LLM or generate AI analysis at runtime. AI coding assistance was used during development.

## Licence

No licence has been added yet. All rights are reserved unless and until a licence is published.
