"""Save and load per-case results, so two systems can be compared on the SAME cases later.

A result file is JSON: {"name": ..., "correct": {case_id: true/false}, "fields": {...}}.
'correct' means ALL fields of the case were right (the strict reading used in Chapter 7).
"""
import json
from pathlib import Path

from . import config
from .evalkit import FIELDS, score_case

EVAL_FILE = config.DATA_DIR / "eval" / "triage_eval_240.jsonl"


def load_eval_cases(path=EVAL_FILE, limit=None) -> list:
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    return rows[:limit] if limit else rows


# [snip:score]
def score_system(name: str, cases: list, predict, path=None) -> dict:
    """Run `predict(text, cve_id)` on each case. An exception counts as wrong, not as a crash."""
    correct, per_field, errors = {}, {f: 0 for f in FIELDS}, 0
    for case in cases:
        try:
            scores = score_case(predict(case["text"], case["id"]), case)
        except Exception:                              # noqa: BLE001 - a failed call is wrong
            scores, errors = {f: False for f in FIELDS}, errors + 1
        correct[case["id"]] = all(scores.values())
        for field in FIELDS:
            per_field[field] += scores[field]
    result = {"name": name, "n": len(cases), "errors": errors, "correct": correct,
              "fields": {f: per_field[f] / len(cases) for f in FIELDS}}
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result
# [/snip]


def load_result(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def aligned(a: dict, b: dict) -> tuple:
    """The two systems' results as equal-length lists over the cases both have, in id order."""
    ids = sorted(set(a["correct"]) & set(b["correct"]))
    if not ids:
        raise ValueError("the two result files share no cases")
    return [a["correct"][i] for i in ids], [b["correct"][i] for i in ids], ids
