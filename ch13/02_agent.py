"""Stage 2: the CVE analyst as a LangChain agent."""
import sys

from langchain.agents import create_agent
from langchain.agents.middleware import (ModelCallLimitMiddleware, ToolCallLimitMiddleware,
                                         wrap_tool_call)
from langchain_core.messages import ToolMessage

from aie.guard import BUDGET
from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt
from aie.trace import print_trace


# [snip:agent]
@wrap_tool_call
def tool_errors_as_text(request, handler):
    """If a tool raises, tell the model what went wrong instead of crashing the run."""
    try:
        return handler(request)
    except Exception as exc:  # noqa: BLE001
        return ToolMessage(content=f"Tool error: {exc}", tool_call_id=request.tool_call["id"])


agent = create_agent(
    model=chat("smart"),
    tools=CVE_TOOLS,
    system_prompt=load_prompt("analyst_system"),
    middleware=[
        tool_errors_as_text,
        ModelCallLimitMiddleware(run_limit=8),
        ToolCallLimitMiddleware(run_limit=10),
    ],
    name="cve_analyst",
)
# [/snip]

question = " ".join(sys.argv[1:]) or "Should we patch CVE-2099-0001 this week?"
result = agent.invoke({"messages": [{"role": "user", "content": question}]})

print_trace(result["messages"])
print("\nFINAL:", result["messages"][-1].text)
print(BUDGET.summary())
