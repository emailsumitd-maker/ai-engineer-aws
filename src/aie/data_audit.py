"""Look at a customer's data BEFORE promising anything. CSV or JSON-lines in, a report out.

It answers the questions that decide a project's first week: how many rows, which columns are
mostly empty, are the ids unique, are dates in one format, is there personal data or a secret
in the text, and is the text damaged (wrong encoding, stray spaces).
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

# [snip:patterns]
DATE_FORMATS = {
    "YYYY-MM-DD": re.compile(r"^\d{4}-\d{2}-\d{2}"),
    "xx/xx/YYYY": re.compile(r"^\d{1,2}/\d{1,2}/\d{4}"),
    "DD-Mon-YYYY": re.compile(r"^\d{1,2}-[A-Za-z]{3}-\d{4}"),
}
PII = {
    "email": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    # Rough: international format only (+44 20 ...). Dates and ids must not match.
    "phone": re.compile(r"\+\d{1,3}[\d ()-]{7,14}\d"),
    "aws_access_key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}
MOJIBAKE = re.compile("Ã[\u0080-\u00bf]|â€")
# [/snip]


def read_rows(path) -> list:
    path = Path(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return list(csv.DictReader(text.splitlines()))


def audit_rows(rows: list, key: str = None) -> dict:
    columns = sorted({c for r in rows for c in r})
    report = {"rows": len(rows), "columns": {}, "problems": []}
    for col in columns:
        # [snip:column]
        values = [r.get(col) for r in rows]
        filled = [str(v) for v in values if v not in (None, "")]
        info = {"empty_pct": round(100 * (1 - len(filled) / max(len(rows), 1)), 1),
                "distinct": len(set(filled))}
        formats = Counter(name for v in filled for name, rx in DATE_FORMATS.items()
                          if rx.match(v.strip()))
        if formats and sum(formats.values()) >= 0.5 * len(filled):
            info["date_formats"] = dict(formats)
            if len(formats) > 1:
                report["problems"].append(f"{col}: dates in {len(formats)} different formats")
        padded = sum(1 for v in filled if v != v.strip())
        if padded:
            info["padded_values"] = padded
        if info["empty_pct"] >= 30:
            report["problems"].append(f"{col}: {info['empty_pct']}% empty")
        report["columns"][col] = info
        # [/snip]
    if key:
        counts = Counter(str(r.get(key)) for r in rows if r.get(key) not in (None, ""))
        dupes = {k: n for k, n in counts.items() if n > 1}
        report["duplicate_keys"] = len(dupes)
        if dupes:
            report["problems"].append(f"{key}: {len(dupes)} ids appear more than once")
    # [snip:scan]
    hits = Counter()
    damaged = 0
    for r in rows:
        for v in r.values():
            text = str(v or "")
            damaged += bool(MOJIBAKE.search(text))
            for name, rx in PII.items():
                if rx.search(text):
                    hits[name] += 1
    report["sensitive_hits"] = dict(hits)
    for name in ("aws_access_key", "private_key"):
        if hits[name]:
            label = {"aws_access_key": "an AWS access key", "private_key": "a private key"}[name]
            report["problems"].append(f"{hits[name]} cells contain {label}: "
                                      "do not send this data anywhere until it is removed")
    if hits["email"] or hits["phone"]:
        report["problems"].append("personal data (e-mail or phone) is present: decide masking "
                                  "before any model sees it")
    # [/snip]
    if damaged:
        report["problems"].append(f"{damaged} cells look like text with the wrong encoding")
    return report


def audit_file(path, key: str = None) -> dict:
    return audit_rows(read_rows(path), key)
