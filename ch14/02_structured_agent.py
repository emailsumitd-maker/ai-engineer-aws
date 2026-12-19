"""Stage 2b: the agent returns a TriageDecision, and code checks it against the evidence."""
import sys

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy

from aie.data import dossier
from aie.decision import TriageDecision, check_decision, policy_priority
from aie.guard import BUDGET
from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt

cve = sys.argv[1] if len(sys.argv) > 1 else "CVE-2099-0001"
# [snip:agent]
agent = create_agent(
    model=chat("smart"),
    tools=CVE_TOOLS,
    system_prompt=load_prompt("analyst_system"),
    response_format=ToolStrategy(TriageDecision, handle_errors=True),
)
result = agent.invoke({"messages": [{"role": "user", "content": f"Triage {cve}."}]})

decision: TriageDecision = result["structured_response"]
print(decision.model_dump_json(indent=2))

evidence = dossier(cve)
print("\npolicy says     :", policy_priority(evidence))
print("problems found  :", check_decision(decision, evidence) or "none")
# [/snip]
print(BUDGET.summary())
