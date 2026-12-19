"""Weekly briefing: main agent plans and writes; a sub-agent gathers evidence per CVE."""
import pathlib

from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from langchain.agents.middleware import TodoListMiddleware

from aie import config
from aie.guard import BUDGET
from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt

OUT = pathlib.Path(config.OUT_DIR / "briefing").resolve()
OUT.mkdir(parents=True, exist_ok=True)

# [snip:subagent]
researcher = {
    "name": "cve-researcher",
    "description": "Gathers KEV, EPSS and record evidence for ONE CVE and returns a short, "
                   "sourced report. Give it exactly one CVE ID per task.",
    "system_prompt": load_prompt("analyst_system") +
                     "\nReturn at most 120 words. Include the data source.",
    "tools": CVE_TOOLS,
    "model": chat("fast"),
}
# [/snip]

MAIN = """You write the weekly vulnerability briefing for a security manager.
Plan first with the to-do list. For each CVE, delegate evidence gathering to cve-researcher
(one CVE per task). Never state a fact that no researcher reported.
Finish by writing /briefing.md: a one-line summary, a table of CVE, priority, reason, and a
section 'What we could not check'. Use plain language."""

# [snip:main]
agent = create_deep_agent(
    model=chat("smart"),
    system_prompt=MAIN,
    subagents=[researcher],
    middleware=[TodoListMiddleware()],
    backend=FilesystemBackend(root_dir=str(OUT), virtual_mode=True),
)
# [/snip]

cves = "CVE-2099-0001, CVE-2099-0002, CVE-2099-0003, CVE-2099-0004"
result = agent.invoke({"messages": [{"role": "user", "content": f"Briefing for: {cves}"}]})
print(result["messages"][-1].text)
print("\nfiles written under", OUT)
for p in sorted(OUT.rglob("*")):
    print("  ", p.relative_to(OUT))
print(BUDGET.summary())
