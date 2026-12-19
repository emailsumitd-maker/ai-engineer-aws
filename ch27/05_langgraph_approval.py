"""The approval workflow on REAL LangGraph with DynamoDB checkpoints.

Two ways to run (the second needs the DynamoDB table from Chapter 16):
  uv run python ch27/05_langgraph_approval.py start CVE-2099-0001
  uv run python ch27/05_langgraph_approval.py approve CVE-2099-0001 yes
Add --memory to use InMemorySaver (then both steps must run in ONE process; try it first).
Cost: one model call per draft plus tiny DynamoDB reads and writes.
"""
import sys

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from aie import config
from aie.approval_graph import ApprovalState, wire_approval
from aie.lc_drafter import llm_drafter
from aie.models import chat

args = [a for a in sys.argv[1:] if not a.startswith("--")]
# [snip:saver]
if "--memory" in sys.argv:
    from langgraph.checkpoint.memory import InMemorySaver
    saver = InMemorySaver()
else:
    from langgraph_checkpoint_aws import DynamoDBSaver
    saver = DynamoDBSaver(table_name="aie-checkpoints", region_name=config.AWS_REGION,
                          ttl_seconds=24 * 3600)
# [/snip]

# [snip:build]
graph = wire_approval(StateGraph(ApprovalState), START, END, llm_drafter(chat("smart")),
                      interrupt, ticket_path=config.OUT_DIR / "ch21_tickets_live.jsonl"
                      ).compile(checkpointer=saver)
# [/snip]

# [snip:run]
command, cve = args[0], args[1]
run = {"configurable": {"thread_id": f"approval-{cve}"}, "recursion_limit": 25}

if command == "start":
    result = graph.invoke({"cve_id": cve}, run)
else:
    answer = {"approved": args[2].lower() == "yes", "by": "you"}
    result = graph.invoke(Command(resume=answer), run)
# [/snip]

paused = result.get("__interrupt__")
if paused:
    print("PAUSED. Question:", paused[0].value["question"])
    print("Resume with:  approve", cve, "yes|no")
else:
    ticket = (result.get("ticket") or {}).get("ticket")
    print("status:", result.get("status"), "| ticket:", ticket)
    print("log:", *result.get("log", []), sep="\n  ")
