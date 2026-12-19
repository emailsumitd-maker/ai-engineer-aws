"""Watch the three useful stream modes on the real LangGraph approval graph.

Needs Bedrock (model) and langgraph. In-memory checkpoints, so the run pauses and then ends
with the process; the point here is the SHAPE of the chunks. Cost: one model call per draft.
"""
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from aie import config
from aie.approval_graph import ApprovalState, wire_approval
from aie.lc_drafter import llm_drafter
from aie.models import chat
from aie.sse import chunk_to_event

graph = wire_approval(StateGraph(ApprovalState), START, END, llm_drafter(chat("smart")),
                      interrupt, ticket_path=config.OUT_DIR / "ch30_live_tickets.jsonl"
                      ).compile(checkpointer=InMemorySaver())
run = {"configurable": {"thread_id": "stream-demo"}, "recursion_limit": 25}

# [snip:modes]
for chunk in graph.stream({"cve_id": "CVE-2099-0001"}, run,
                          stream_mode=["updates", "messages", "custom"], version="v2"):
    print(chunk["type"], "->", chunk_to_event(chunk))
# [/snip]
