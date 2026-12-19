"""Score a file of model answers against the 240 evaluation cases, then run the gate. Offline.

    python ch40/04_score_predictions.py --demo                 # writes demo answers from reader v3
    python ch40/04_score_predictions.py --demo --broken        # every 6th answer is prose, not JSON
    python ch40/04_score_predictions.py out/preds.jsonl data/eval/baseline_v2.json

A predictions file has one JSON object per line: {"id": ..., "answer": "<the model's text>"}.
The answer text is parsed as JSON; text that is not valid JSON counts as a wrong answer, never as
a crash. With a tuned model, write the file by calling it on each evaluation text (the same system
prompt as in training), then score it here with the same gate as Chapter 36.
"""
import json
import sys
from pathlib import Path

from aie import config
from aie.evalfiles import aligned, load_eval_cases, load_result, score_system
from aie.evalstats import gate


# [snip:predict]
def make_predict(preds: dict):
    """A predict function that returns what the file says; unusable answers raise."""
    from aie.triage_baselines import Prediction

    def predict(text, cve_id):
        data = json.loads(preds[cve_id])
        return Prediction(data["attack_vector"], data["needs_login"], data.get("impact", []))
    return predict
# [/snip]


path = Path(config.ROOT / "out" / "preds.jsonl")
if "--demo" in sys.argv:
    from aie.triage_baselines import v3
    rows = []
    for c in load_eval_cases():
        p = v3(c["text"], c["id"])
        answer = json.dumps({"attack_vector": p.attack_vector, "needs_login": p.needs_login,
                             "impact": p.impact})
        if "--broken" in sys.argv and len(rows) % 6 == 0:
            answer = "The flaw can be reached over the network and needs no login."
        rows.append({"id": c["id"], "answer": answer})
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    print(f"wrote {len(rows)} demo answers to {path.relative_to(config.ROOT)}")
    sys.exit(0)

preds_path, baseline_path = Path(sys.argv[1]), Path(sys.argv[2])
preds = {r["id"]: r["answer"] for r in map(json.loads, preds_path.read_text().splitlines())}
cases = load_eval_cases()
result = score_system("tuned", cases, make_predict(preds), config.ROOT / "out" / "eval_tuned.json")
baseline = load_result(baseline_path)
a, b, ids = aligned(baseline, result)
verdict = gate(a, b)
print(f"baseline {baseline['name']}: {sum(a)}/{len(ids)}   tuned: {sum(b)}/{len(ids)}")
print(f"answers that were not valid JSON or were missing: {result['errors']}")
print("GATE:", "PASS" if verdict["passed"] else "FAIL", *verdict["reasons"])
sys.exit(0 if verdict["passed"] else 1)
