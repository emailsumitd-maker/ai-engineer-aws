"""Put the session policy around real LangChain tools. Needs langchain.

The wrapper decides BEFORE the tool runs. A denied call returns text the model can read; a
call that needs a person is held and recorded, never executed.
"""
from langchain_core.tools import StructuredTool

from .agent_policy import Session


# [snip:guard]
def guard_tool(tool, session: Session, held: list):
    """Return a copy of `tool` that asks `session` for permission first."""
    inner = tool.func                        # tools made with @tool on a normal function

    def run(**kwargs):
        decision = session.check(tool.name, kwargs)
        if decision.action == "deny":
            return f"BLOCKED by policy: {decision.reason}"
        if decision.action == "ask":
            held.append((tool.name, kwargs, decision.reason))
            return f"HELD for human approval: {decision.reason}. The action has NOT been done."
        result = inner(**kwargs)
        session.observe(tool.name, str(result))
        return result

    return StructuredTool.from_function(func=run, name=tool.name, description=tool.description,
                                        args_schema=tool.args_schema)
# [/snip]
