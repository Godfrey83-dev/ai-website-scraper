import csv
import io

from exporter import to_csv_bytes


def sample_page(text):
    return {
        "url": "https://example.com",
        "title": "Example",
        "meta_description": "",
        "h1": [],
        "h2": [],
        "h3": [],
        "emails": [],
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
    # The mitigation is applied to CSV cells only; JSON output remains unchanged.
    from exporter import to_json

    payload = [sample_page("=1+1")]
    assert '"text": "=1+1"' in to_json(payload)
