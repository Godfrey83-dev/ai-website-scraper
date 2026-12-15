import json
import pandas as pd


FORMULA_PREFIXES = ("=", "+", "-", "@")


def _safe_csv_cell(value):
    """Prevent extracted text from being interpreted as a spreadsheet formula."""
    if not isinstance(value, str):
        return value

    candidate = value.lstrip(" \t\r\n")
    if candidate.startswith(FORMULA_PREFIXES) or candidate.startswith(("\t", "\r")):
        return "'" + value

    return value


def to_json(data):
    return json.dumps(data, indent=2, ensure_ascii=False)


def to_csv_bytes(data):
    rows = []
    for page in data:
        rows.append({
            "url": page["url"],
            "title": page["title"],
            "meta_description": page["meta_description"],
            "h1": " | ".join(page["h1"]),
            "h2": " | ".join(page["h2"]),
            "h3": " | ".join(page["h3"]),
            "emails": " | ".join(page["emails"]),
            "phones": " | ".join(page["phones"]),
            "text": page["text"]
        })

    safe_rows = [
        {key: _safe_csv_cell(value) for key, value in row.items()}
        for row in rows
    ]
    df = pd.DataFrame(safe_rows)
    return df.to_csv(index=False).encode("utf-8")


def to_markdown(data):
    parts = []
    for page in data:
        parts.append(f"## {page['url']}\\n")
        parts.append(f"**Title:** {page['title']}\\n")
        parts.append(f"**Meta Description:** {page['meta_description']}\\n")
        parts.append(f"**H1:** {', '.join(page['h1'])}\\n")
        parts.append(f"**H2:** {', '.join(page['h2'])}\\n")
        parts.append(f"**Emails:** {', '.join(page['emails'])}\\n")
        parts.append(f"**Phones:** {', '.join(page['phones'])}\\n")
        parts.append("### Text\\n")
        parts.append(page["text"])
        parts.append("\\n---\\n")
    return "\\n".join(parts)
