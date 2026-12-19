"""Re-run the Chapter 7 comparison using a LangChain chain and parallel batch calls."""
from aie.evalkit import load_cases, report, run_eval
from aie.guard import BUDGET
from aie.models import chat
from aie.prompts import load_prompt, wrap_untrusted
from aie.schemas import TriageNote

cases = load_cases()
model = chat("fast").with_structured_output(TriageNote)


def predictor(prompt_name: str):
    system = load_prompt(prompt_name)

    def predict(text: str, cve_id: str) -> TriageNote:
        return model.invoke([("system", system), ("human", f"{cve_id}: " + wrap_untrusted(text))])

    return predict


for name in ("triage_a", "triage_b", "triage_c"):
    print(report(name, run_eval(cases, predictor(name))))
print(BUDGET.summary())
