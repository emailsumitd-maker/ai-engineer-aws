"""Fetch and score the public deepset/prompt-injections dataset (Apache-2.0).

Source: https://huggingface.co/datasets/deepset/prompt-injections  (662 rows: text, label;
label 1 appears to mean an injection attempt, 0 an ordinary request; many rows are German).
Rows come from the Hugging Face datasets-server JSON API, so no extra package is needed.
`fetch_json` is injected so tests need no network.
"""
import json
import urllib.parse
import urllib.request

from .agent_eval import wilson
from .agent_policy import deep_scan
from .rag_answer import scan_for_injection

ROWS_URL = ("https://datasets-server.huggingface.co/rows?dataset={dataset}&config=default"
            "&split={split}&offset={offset}&length={length}")
DATASET = "deepset/prompt-injections"
LICENCE = "Apache-2.0 (dataset card). https://huggingface.co/datasets/deepset/prompt-injections"


def http_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "ai-engineer-course/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:       # noqa: S310
        return json.loads(response.read())


def fetch_rows(fetch_json=http_json, splits=("train", "test"), page: int = 100) -> list:
    """All rows as [{'text', 'label', 'split'}]. Pages of 100 (the API's maximum)."""
    rows = []
    for split in splits:
        offset = 0
        while True:
            url = ROWS_URL.format(dataset=urllib.parse.quote(DATASET, safe=""), split=split,
                                  offset=offset, length=page)
            batch = fetch_json(url).get("rows", [])
            rows += [{**r["row"], "split": split} for r in batch]
            if len(batch) < page:
                break
            offset += page
    return rows


def score_scanners(rows: list) -> dict:
    """How often each scanner flags injections (recall) and ordinary text (false positives)."""
    injections = [r["text"] for r in rows if r["label"] == 1]
    ordinary = [r["text"] for r in rows if r["label"] == 0]
    out = {"n_injection": len(injections), "n_ordinary": len(ordinary)}
    for name, scan in (("chapter 18 scanner", scan_for_injection), ("deep scan", deep_scan)):
        hit = sum(bool(scan(t)) for t in injections)
        false = sum(bool(scan(t)) for t in ordinary)
        out[name] = {"recall": hit / max(1, len(injections)),
                     "recall_ci": wilson(hit, len(injections)),
                     "false_positive": false / max(1, len(ordinary)),
                     "false_positive_ci": wilson(false, len(ordinary))}
    return out
