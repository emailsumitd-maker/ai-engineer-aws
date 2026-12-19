"""Score the REAL models on the 240 cases and write result files. Needs Bedrock.

    uv run python ch36/07_live_compare.py --limit 40      (a cheap first look)
    uv run python ch36/07_live_compare.py                 (all 240 cases, both tiers)
Cost: one model call per case per tier (480 for the full run) plus retries, with small prompts
and answers. Raise MAX_MODEL_CALLS and MAX_TOTAL_TOKENS in .env first, check the Bedrock
pricing page for your two models, and run the --limit pass before the full one.
Then compare with the same scripts as before:
    uv run python ch36/02_compare.py out/eval_fast.json out/eval_smart.json
"""
import sys

from aie.evalfiles import load_eval_cases, score_system
from aie.guard import BUDGET
from aie.prompts import wrap_untrusted
from aie.schemas import TriageNote
from aie.structured import extract

limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
cases = load_eval_cases(limit=limit)
INSTRUCTION = ("Extract the facts about the vulnerability from the text. Use 'unknown' when the "
               "text does not say. Describe the flaw itself, not the advisory around it.")


def reader(tier: str):
    def predict(text: str, cve_id: str):
        return extract(f"{cve_id}: " + wrap_untrusted(text), TriageNote,
                       instruction=INSTRUCTION, tier=tier, label=f"eval-{tier}")
    return predict


for tier in ("fast", "smart"):
    result = score_system(tier, cases, reader(tier), f"out/eval_{tier}.json")
    right = sum(result["correct"].values())
    print(f"{tier}: {right}/{result['n']} fully right, {result['errors']} errors")
print(BUDGET.summary())
