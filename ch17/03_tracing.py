"""Trace just one agent run, even if tracing is off globally."""
import langsmith as ls

from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt
from langchain.agents import create_agent

agent = create_agent(chat("smart"), CVE_TOOLS, system_prompt=load_prompt("analyst_system"))
inputs = {"messages": [{"role": "user", "content": "Triage CVE-2099-0001."}]}

with ls.tracing_context(enabled=True):    # documented: trace only calls inside this block
    agent.invoke(inputs)
print("Open your LangSmith project and find the run.")
