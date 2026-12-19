"""Ask a question that needs evidence. The model decides which tools to call."""
import sys

from aie.cve_tools import CVE_TOOLS
from aie.guard import BUDGET
from aie.toolloop import run_agent

SYSTEM = (
    "You are a vulnerability triage analyst. Use the tools to get facts; never guess "
    "identifiers, dates or scores. If a tool returns no data, say so. Answer in at most "
    "five sentences and cite which tool each fact came from."
)
question = " ".join(sys.argv[1:]) or (
    "Is CVE-2099-0001 being exploited in the wild, and how likely is exploitation soon?"
)

result = run_agent(question, CVE_TOOLS, system=SYSTEM, verbose=True)
print("\nanswer:", result.answer)
print(f"stopped: {result.stopped} after {result.steps} model call(s)")
print(BUDGET.summary())
