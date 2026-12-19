"""The model-backed mapper on real ATT&CK data. Needs Bedrock and the data.

    uv run python scripts/fetch_data.py                  # real ATT&CK file
    uv run python scripts/make_mapper_cases.py           # 200 real labelled cases
    uv run python ch46/04_live_mapper.py 30              # 30 cases first: it costs tokens
Prints precision, recall and F1 for the stand-ins and for the model, how many answers needed a
retry, and how many never passed the checker. Stops at the call limit in your .env.
"""

import json
import sys

from aie.data import data_dir, load_attack
from aie.evalstats import gate
from aie.mapper import Catalogue, evaluate, retrieval_mapper
from aie.mapper_live import map_with_model
from aie.models import chat

limit = int(sys.argv[1]) if len(sys.argv) > 1 else 30
path = data_dir("raw") / ".." / "eval" / "mapper_real.jsonl"
cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()][:limit]
catalogue = Catalogue(load_attack(data_dir("raw") / "attack.json"), "raw")
model = chat("smart")
tries = []


def model_mapper(report, cat):
    out = map_with_model(model, report, cat)
    tries.append(out["tries"])
    if out["decision"] is None:  # never passed the checker: treat as empty
        raise ValueError("; ".join(out["problems"][:2]))
    return out["decision"]


base = evaluate("retrieval_mapper", cases, retrieval_mapper, catalogue)
live = evaluate("model", cases, model_mapper, catalogue)
for r in (base, live):
    print(
        f"{r['name']:<17} P {r['precision']:.2f}  R {r['recall']:.2f}  F1 {r['f1']:.2f}  "
        f"exact {sum(r['correct'].values())}/{r['n']}  errors {r['errors']}"
    )
ids = [c["id"] for c in cases]
verdict = gate([base["correct"][i] for i in ids], [live["correct"][i] for i in ids])
print(
    f"gate vs retrieval_mapper: {'PASS' if verdict['passed'] else 'FAIL'}, p = {verdict['p']:.3f}"
)
print(f"answers needing a retry: {sum(t > 1 for t in tries)} of {len(tries)}")
