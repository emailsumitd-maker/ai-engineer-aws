"""A release gate: exit code 0 = ship, 1 = stop. Runs offline.

    uv run python ch36/06_gate.py out/eval_v1.json out/eval_v2.json     (baseline, candidate)
Put this in the pipeline of Chapter 38 after the evaluation step.
"""
import sys

from aie.evalfiles import aligned, load_result
from aie.evalstats import gate

if len(sys.argv) != 3:
    sys.exit("usage: 06_gate.py BASELINE.json CANDIDATE.json")
base, cand = load_result(sys.argv[1]), load_result(sys.argv[2])
a, b, ids = aligned(base, cand)
verdict = gate(a, b, max_drop=0.03)
print(f"baseline {base['name']}: {sum(a)}/{len(ids)}   "
      f"candidate {cand['name']}: {sum(b)}/{len(ids)}")
print(f"only baseline right: {verdict['only_baseline']}, only candidate right: "
      f"{verdict['only_candidate']}, exact p = {verdict['p']:.3f}")
if verdict["passed"]:
    print("GATE: PASS")
else:
    print("GATE: FAIL")
    for reason in verdict["reasons"]:
        print("  -", reason)
sys.exit(0 if verdict["passed"] else 1)
