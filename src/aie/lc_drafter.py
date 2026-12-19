"""A model-backed drafter for the triage graph. Needs langchain-aws and Bedrock access."""
import json

from .decision import TriageDecision
from .prompts import load_prompt, wrap_untrusted


# [snip:drafter]
def llm_drafter(model):
    """Return drafter(evidence, problems) -> decision dict, using structured output."""
    structured = model.with_structured_output(TriageDecision)
    system = load_prompt("graph_drafter")

    def draft(evidence: dict, problems: list) -> dict:
        text = wrap_untrusted(json.dumps(evidence, default=str, indent=1), "evidence")
        if problems:
            text += "\nProblems with your previous draft:\n- " + "\n- ".join(problems)
        result = structured.invoke([("system", system), ("human", text)])
        return result.model_dump()

    return draft
# [/snip]
