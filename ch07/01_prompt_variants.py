"""Run prompts A, B and C on the labelled cases with your MODEL_FAST. Costs a few cents."""
from aie.evalkit import load_cases, report, run_eval
from aie.guard import BUDGET
from aie.prompts import load_prompt, wrap_untrusted
from aie.schemas import TriageNote
from aie.structured import extract

cases = load_cases()
print(f"{len(cases)} cases x 3 prompts = {3 * len(cases)} model calls (budget: "
      f"{BUDGET.max_calls})\n")


def make_predictor(prompt_name: str):
    instruction = load_prompt(prompt_name)

    def predict(text: str, cve_id: str) -> TriageNote:
        return extract(f"{cve_id}: " + wrap_untrusted(text), TriageNote,
                       instruction=instruction, label=prompt_name)

    return predict


for name in ("triage_a", "triage_b", "triage_c"):
    print(report(name, run_eval(cases, make_predictor(name))))
print("\n" + BUDGET.summary())
