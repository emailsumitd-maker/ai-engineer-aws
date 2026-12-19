"""A model-backed generator for the Reflexion graph. Needs langchain-aws and Bedrock access."""
import json

from .decision import TriageDecision
from .prompts import load_prompt, wrap_untrusted


# [snip:gen]
def llm_generator(model):
    """Return generate(evidence, hints) -> decision dict. `hints` are lessons and problems."""
    structured = model.with_structured_output(TriageDecision)
    system = load_prompt("graph_drafter")

    def generate(evidence: dict, hints: list) -> dict:
        text = wrap_untrusted(json.dumps(evidence, default=str, indent=1), "evidence")
        if hints:
            text += "\nLessons from earlier attempts (follow them):\n- " + "\n- ".join(hints)
        return structured.invoke([("system", system), ("human", text)]).model_dump()

    return generate
# [/snip]
