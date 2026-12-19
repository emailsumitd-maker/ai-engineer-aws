"""A supervisor agent that calls two specialist agents as tools. Needs Bedrock.

Cost: roughly 3 to 4 model calls per briefing in the simplest path (supervisor, intel agent,
hunt agent, supervisor again), more when a specialist uses several tools. All agents share
the course budget through models.chat, so MAX_MODEL_CALLS caps the whole team.
"""
import sys

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ToolCallLimitMiddleware
from langchain.tools import tool

from aie.guard import BUDGET
from aie.lc_rag import make_search_tool
from aie.lc_tools import attack_search, cve_record, epss_lookup, kev_lookup
from aie.models import chat
from aie.prompts import load_prompt
from aie.ragkit import build

_, vec, kw = build()
# [snip:agents]
limits = [ModelCallLimitMiddleware(run_limit=6), ToolCallLimitMiddleware(run_limit=8)]

intel_agent = create_agent(chat("fast"), [kev_lookup, epss_lookup, cve_record],
                           system_prompt=load_prompt("specialist_intel"),
                           middleware=limits, name="intel")
search_notes, _retrieved = make_search_tool(vec, kw, "guest")
hunt_agent = create_agent(chat("fast"), [attack_search, search_notes],
                          system_prompt=load_prompt("specialist_hunt"),
                          middleware=limits, name="hunt")
# [/snip]


# [snip:tools]
def ask(agent, request: str) -> str:
    """Run a specialist. Only its FINAL message goes back to the supervisor."""
    result = agent.invoke({"messages": [{"role": "user", "content": request}]})
    return result["messages"][-1].text


@tool("intel_specialist", description="Facts about ONE CVE: KEV, EPSS, product, CWE, summary. "
      "Input: a clear request that names the CVE id. Returns at most 6 short lines.")
def intel_specialist(request: str) -> str:
    return ask(intel_agent, request)


@tool("hunt_specialist", description="Detection leads for a flaw: related notes and ATT&CK "
      "techniques. Input: the flaw description. Returns at most 3 leads with ids.")
def hunt_specialist(request: str) -> str:
    return ask(hunt_agent, request)
# [/snip]


# [snip:sup]
supervisor = create_agent(chat("smart"), [intel_specialist, hunt_specialist],
                          system_prompt=load_prompt("supervisor_brief"),
                          middleware=limits, name="supervisor")
# [/snip]

cve = sys.argv[1] if len(sys.argv) > 1 else "CVE-2099-0001"
result = supervisor.invoke({"messages": [{"role": "user", "content": f"Brief me on {cve}."}]})
print(result["messages"][-1].text)
print(BUDGET.summary())
