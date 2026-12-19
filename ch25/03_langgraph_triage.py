"""The same workflow on REAL LangGraph with a model as the drafter. Needs Bedrock.

Cost: one model call per draft. About 4 CVEs x 1 to 3 drafts. Raise MAX_MODEL_CALLS to 30.
"""
from langgraph.graph import END, START, StateGraph

from aie import config
from aie.guard import BUDGET
from aie.lc_drafter import llm_drafter
from aie.models import chat
from aie.triage_graph import TriageState, wire

# [snip:build]
tickets = config.OUT_DIR / "ch25_tickets_live.jsonl"
builder = wire(StateGraph(TriageState), START, END, llm_drafter(chat("smart")),
               ticket_path=tickets)
graph = builder.compile()

print(graph.get_graph().draw_mermaid())
# [/snip]

for cve in ("CVE-2099-0001", "CVE-2099-0003"):
    out = graph.invoke({"cve_id": cve}, config={"recursion_limit": 20})
    print(f"\n{cve}: {out['status']} after {out['drafts']} draft(s)")
    for line in out["log"]:
        print("  -", line)
print(BUDGET.summary())
