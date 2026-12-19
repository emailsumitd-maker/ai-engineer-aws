"""Score two simple rule-based readers on 240 labelled descriptions. Runs offline.

First:  uv run python scripts/make_triage_eval.py
Writes out/eval_v1.json, eval_v2.json and eval_v3.json: the format script 07 also writes.
"""
from aie.agent_eval import wilson
from aie.evalfiles import load_eval_cases, score_system
from aie.triage_baselines import v1, v2, v3

cases = load_eval_cases()
print(f"{len(cases)} cases\n")
for name, predict in (("v1", v1), ("v2", v2), ("v3", v3)):
    result = score_system(name, cases, predict, f"out/eval_{name}.json")
    right = sum(result["correct"].values())
    low, high = wilson(right, result["n"])
    fields = "  ".join(f"{f} {x:.0%}" for f, x in result["fields"].items())
    print(f"{name}: all fields right in {right}/{result['n']} = {right / result['n']:.1%} "
          f"(95% interval {low:.1%} to {high:.1%})")
    print(f"    {fields}")
