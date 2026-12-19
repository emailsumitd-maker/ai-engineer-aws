"""A model-backed ATT&CK mapper. Needs langchain-aws and Bedrock access for real use.

The loop is the one of Chapter 29: draft, check with the deterministic checker, and if there are
problems send them back once or twice. If the problems remain, return the problems instead of
a wrong answer. The model object is passed in, so the loop is tested offline with a fake.
"""

from .mapper import Catalogue, MappingDecision, check_mapping
from .prompts import load_prompt, wrap_untrusted

MAX_TRIES = 3


def candidates_text(report: str, catalogue: Catalogue, k: int = 8) -> str:
    """The k techniques most likely to matter, so the prompt stays small."""
    rows = {}
    for s in report.split("."):
        for _, t in catalogue.top(s, k=3):
            rows[t["id"]] = t
    lines = [f"{t['id']}  {t['name']}: {t['description'][:160]}" for t in list(rows.values())[:k]]
    return "\n".join(lines) or "(no candidates found by keyword search)"


# [snip:loop]
def map_with_model(model, report: str, catalogue: Catalogue, max_tries: int = MAX_TRIES) -> dict:
    """Returns {"decision": MappingDecision|None, "problems": [...], "tries": n}."""
    structured = model.with_structured_output(MappingDecision)
    system = load_prompt("mapper")
    problems: list = []
    decision = None
    for attempt in range(1, max_tries + 1):
        human = (
            wrap_untrusted(report, "report", max_chars=6000)
            + "\n\nCandidates:\n"
            + candidates_text(report, catalogue)
            + f"\n\ndata_source must be {catalogue.data_source!r}."
        )
        if problems:
            human += "\nProblems with your previous answer:\n- " + "\n- ".join(problems)
        decision = structured.invoke([("system", system), ("human", human)])
        problems = check_mapping(decision, report, catalogue)
        if not problems:
            return {"decision": decision, "problems": [], "tries": attempt}
    return {"decision": None, "problems": problems, "tries": max_tries}
# [/snip]
