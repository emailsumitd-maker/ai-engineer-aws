"""Save the currently deployed system's per-case results as the baseline for the next gate.

    uv run python scripts/freeze_baseline.py --system v2
Writes data/eval/baseline_v2.json. Commit it. After each release, replace it with the
results of the release you just shipped (from the live evaluation), so the next change is
compared with what is actually running.
"""
import argparse

from aie import config
from aie.evalfiles import load_eval_cases, score_system
from aie.triage_baselines import v1, v2, v3

systems = {"v1": v1, "v2": v2, "v3": v3}
ap = argparse.ArgumentParser()
ap.add_argument("--system", required=True, choices=systems)
args = ap.parse_args()
path = config.DATA_DIR / "eval" / f"baseline_{args.system}.json"
result = score_system(args.system, load_eval_cases(), systems[args.system], path)
print(f"wrote {path}: {sum(result['correct'].values())}/{result['n']} all fields right")
