"""A tiny evaluation kit: run a predictor over labelled cases and score it field by field."""
from pathlib import Path

import yaml

from . import config

FIELDS = ("attack_vector", "needs_login", "impact")


def load_cases(path=None) -> list:
    path = Path(path or config.DATA_DIR / "eval" / "triage_cases.yaml")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


# [snip:score]
def score_case(pred, gold: dict) -> dict:
    """True/False per field. `pred` is any object with those attributes (a TriageNote)."""
    return {
        "attack_vector": pred.attack_vector == gold["attack_vector"],
        "needs_login": pred.needs_login == gold["needs_login"],
        "impact": set(pred.impact) == set(gold["impact"]),
    }
# [/snip]


def run_eval(cases: list, predict) -> dict:
    """`predict(text, cve_id)` returns a prediction. Exceptions count as all-wrong."""
    rows, errors = [], 0
    for case in cases:
        try:
            scores = score_case(predict(case["text"], case["id"]), case)
        except Exception as exc:  # noqa: BLE001 - a failed call is a failed case
            scores, errors = {f: False for f in FIELDS}, errors + 1
            print(f"  error on {case['id']}: {exc}")
        rows.append((case["id"], scores))
    n = len(rows)
    accuracy = {f: sum(s[f] for _, s in rows) / n for f in FIELDS}
    accuracy["all_fields"] = sum(all(s.values()) for _, s in rows) / n
    return {"n": n, "errors": errors, "accuracy": accuracy, "rows": rows}


def report(name: str, result: dict) -> str:
    a = result["accuracy"]
    wrong = [cid for cid, s in result["rows"] if not all(s.values())]
    return (f"{name:<22} vector {a['attack_vector']:.0%}  login {a['needs_login']:.0%}  "
            f"impact {a['impact']:.0%}  all-fields {a['all_fields']:.0%}  "
            f"errors {result['errors']}  wrong: {', '.join(w[-4:] for w in wrong) or 'none'}")
