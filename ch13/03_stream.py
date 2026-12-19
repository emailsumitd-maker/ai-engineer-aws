"""Watch the agent work: one update per step (model, tools, model)."""
from langchain.agents import create_agent

from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt

agent = create_agent(chat("smart"), CVE_TOOLS, system_prompt=load_prompt("analyst_system"))
inputs = {"messages": [{"role": "user", "content": "Is CVE-2099-0002 worth worrying about?"}]}

for chunk in agent.stream(inputs, stream_mode="updates", version="v2"):
    if chunk["type"] == "updates":
        for node, update in chunk["data"].items():
            last = update["messages"][-1]
            calls = getattr(last, "tool_calls", None)
            print(f"[{node}]", f"asks for {[c['name'] for c in calls]}" if calls
                  else (last.text[:100] if hasattr(last, "text") else last))
