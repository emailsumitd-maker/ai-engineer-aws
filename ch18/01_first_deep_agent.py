"""A deep agent with the CVE tools. Watch it plan before it acts."""
from deepagents import create_deep_agent

from aie.guard import BUDGET
from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt
from aie.trace import print_trace

# [snip:first]
agent = create_deep_agent(
    model=chat("smart"),
    tools=CVE_TOOLS,
    system_prompt=load_prompt("analyst_system"),
)
# [/snip]
result = agent.invoke({"messages": [{"role": "user", "content": (
    "Triage CVE-2099-0001, CVE-2099-0002 and CVE-2099-0003 and tell me the order to fix them."
)}]})
print_trace(result["messages"])
print("\n" + BUDGET.summary())
