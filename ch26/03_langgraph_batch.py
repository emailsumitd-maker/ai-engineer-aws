"""The batch workflow on REAL LangGraph with a model drafter. Needs Bedrock.

Cost: one model call per draft; 4 CVEs is about 4 to 8 calls. The cap on parallel work is set
with max_concurrency in the run config (CHECK that key against your LangGraph version).
"""
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from aie import config
from aie.batch_graph import BatchState, wire_batch
from aie.guard import BUDGET
from aie.lc_drafter import llm_drafter
from aie.models import chat
from aie.triage_graph import TriageState, wire

# [snip:build]
triage = wire(StateGraph(TriageState), START, END, llm_drafter(chat("smart")),
              ticket_path=config.OUT_DIR / "ch20_tickets_live.jsonl").compile()
batch = wire_batch(StateGraph(BatchState), START, END, Send, triage).compile()

ids = ["CVE-2099-0001", "CVE-2099-0002", "CVE-2099-0003", "CVE-2099-0004"]
out = batch.invoke({"cve_ids": ids}, config={"recursion_limit": 40, "max_concurrency": 4})
for row in out["report"]["ranked"]:
    print(row)
print(out["report"]["status_counts"], "needs human:", out["report"]["needs_human"])
print(BUDGET.summary())
# [/snip]
