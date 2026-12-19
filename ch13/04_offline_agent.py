"""The whole agent, with real tools and data but a scripted model. Free."""
from langchain.agents import create_agent
from langchain_core.messages import AIMessage

from aie.lc_fake import FakeToolModel, ask
from aie.lc_tools import CVE_TOOLS
from aie.trace import print_trace

script = iter([
    ask("kev_lookup", {"cve_id": "CVE-2099-0001"}),
    AIMessage(content="(scripted) Urgent: in KEV since 2099-01-05. [kev_lookup]"),
])
agent = create_agent(FakeToolModel(messages=script), CVE_TOOLS, system_prompt="Be brief.")
result = agent.invoke({"messages": [{"role": "user", "content": "Patch CVE-2099-0001?"}]})
print_trace(result["messages"])
