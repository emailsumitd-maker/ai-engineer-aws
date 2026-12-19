"""Run the evaluation step exactly as the pipeline does, for a good and a bad candidate. Runs offline.

Needs data/eval/triage_eval_240.jsonl and data/eval/baseline_v2.json
(scripts/make_triage_eval.py, then scripts/freeze_baseline.py --system v2).
The step's EXIT CODE is what the pipeline reads: 0 continues, anything else stops.
"""
import subprocess
import sys

for system in ("v3", "v1"):
    run = subprocess.run(
        [sys.executable, "scripts/ci_eval.py", "--system", system,
         "--baseline", "data/eval/baseline_v2.json", "--out", f"out/candidate_{system}.json"],
        capture_output=True, text=True)
    print(f"--- candidate {system}")
    print(run.stdout.rstrip())
    print(f"exit code {run.returncode} -> the pipeline "
          f"{'continues to the live evaluation' if run.returncode == 0 else 'STOPS here'}\n")
