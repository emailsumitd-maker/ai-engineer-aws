"""The CVE analyst with the standard stack. Then verify the audit chain."""
from langchain.agents import create_agent

from aie.audit import LOG, verify
from aie.guard import BUDGET
from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt
from aie.stack import standard_stack
from aie.trace import print_trace

agent = create_agent(
    model=chat("smart"),
    tools=CVE_TOOLS,
    system_prompt=load_prompt("analyst_system"),
    middleware=standard_stack(),
    name="cve_analyst",
)
question = "My contact is jane.doe@example.com. Is CVE-2099-0001 urgent?"
result = agent.invoke({"messages": [{"role": "user", "content": question}]})
print_trace(result["messages"])
print("\naudit log intact:", verify(LOG.path))
print(BUDGET.summary())
