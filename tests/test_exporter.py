import csv
import io
import json

from exporter import to_csv_bytes, to_json, to_markdown


def sample_page(text):
    return {
        "url": "https://example.com",
        "title": "Example",
        "meta_description": "An example page",
        "h1": ["Welcome"],
        "h2": ["Services"],
        "h3": [],
        "emails": ["hello@example.com"],
        "phones": [],
        "text": text,
    }


def test_csv_export_preserves_normal_text():
    output = to_csv_bytes([sample_page("A normal paragraph.")]).decode("utf-8")
    rows = list(csv.DictReader(io.StringIO(output)))
    assert rows[0]["text"] == "A normal paragraph."


def test_csv_export_prefixes_formula_like_text():
    for dangerous in ("=1+1", "+SUM(A1:A2)", "-1+2", "@SUM(A1:A2)", "  =1+1"):
        output = to_csv_bytes([sample_page(dangerous)]).decode("utf-8")
        rows = list(csv.DictReader(io.StringIO(output)))
        assert rows[0]["text"].startswith("'")


def test_csv_export_keeps_json_export_separate():
    payload = [sample_page("=1+1")]
    parsed = json.loads(to_json(payload))
    assert parsed[0]["text"] == "=1+1"


def test_json_and_markdown_exports_contain_page_content():
    payload = [sample_page("Useful extracted content.")]
    json_output = to_json(payload)
    markdown_output = to_markdown(payload)

    assert "https://example.com" in json_output
    assert "Useful extracted content." in json_output
    assert "## https://example.com" in markdown_output
    assert "**Title:** Example" in markdown_output
    assert "Useful extracted content." in markdown_output
