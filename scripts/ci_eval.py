"""The evaluation step of the pipeline: score a system and compare it with the baseline.

    uv run python scripts/ci_eval.py --system v3 --baseline data/eval/baseline_v2.json
Exit code 0 = the gate passed, 1 = it failed (the pipeline then stops). `--system` names one of
the OFFLINE readers of Chapter 36 (v1, v2, v3). They are rule-based stand-ins, so this step
guards the pipeline and the evaluation code, not your model: the model is judged by the
live-eval job, which runs ch36/07_live_compare.py with real Bedrock models.
When GITHUB_STEP_SUMMARY is set, a short table is added to the run's summary page.
"""
import argparse
import os
import sys
from pathlib import Path

from aie.evalfiles import aligned, load_eval_cases, load_result, score_system
from aie.evalstats import gate
from aie.triage_baselines import v1, v2, v3

SYSTEMS = {"v1": v1, "v2": v2, "v3": v3}

ap = argparse.ArgumentParser()
ap.add_argument("--system", required=True, choices=SYSTEMS)
ap.add_argument("--baseline", required=True)
ap.add_argument("--out", default="out/candidate.json")
ap.add_argument("--max-drop", type=float, default=0.03)
args = ap.parse_args()

Path(args.out).parent.mkdir(parents=True, exist_ok=True)
candidate = score_system(args.system, load_eval_cases(), SYSTEMS[args.system], args.out)
# [snip:gate]
baseline = load_result(args.baseline)
a, b, ids = aligned(baseline, candidate)
verdict = gate(a, b, max_drop=args.max_drop)

lines = [f"baseline {baseline['name']}: {sum(a)}/{len(ids)} all fields right",
         f"candidate {candidate['name']}: {sum(b)}/{len(ids)} all fields right",
         f"only baseline right {verdict['only_baseline']}, only candidate right "
         f"{verdict['only_candidate']}, exact p = {verdict['p']:.3f}",
         "GATE: " + ("PASS" if verdict["passed"] else "FAIL")]
lines += [f"  - {r}" for r in verdict["reasons"]]
print("\n".join(lines))
summary = os.environ.get("GITHUB_STEP_SUMMARY")
if summary:
    with open(summary, "a", encoding="utf-8") as fh:
        fh.write("### Evaluation gate\n\n```\n" + "\n".join(lines) + "\n```\n")
sys.exit(0 if verdict["passed"] else 1)
# [/snip]
