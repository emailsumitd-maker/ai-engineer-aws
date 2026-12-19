"""Two turns on one thread: the agent remembers the first when asked the second."""
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt
from aie.trace import print_trace

# [snip:thread]
agent = create_agent(chat("smart"), CVE_TOOLS, system_prompt=load_prompt("analyst_system"),
                     checkpointer=InMemorySaver())
thread = {"configurable": {"thread_id": "review-1"}}

agent.invoke({"messages": [{"role": "user", "content": "Triage CVE-2099-0001."}]}, thread)
second = agent.invoke(
    {"messages": [{"role": "user", "content": "And is the other one we skipped, "
                   "CVE-2099-0003, more or less urgent than that?"}]}, thread)
print_trace(second["messages"])
# [/snip]

fresh = agent.invoke({"messages": [{"role": "user", "content": "What did we triage first?"}]},
                     {"configurable": {"thread_id": "review-2"}})
print("\nNEW THREAD:", fresh["messages"][-1].text)
