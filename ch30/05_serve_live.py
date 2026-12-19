"""Serve the approval API with REAL LangGraph, Bedrock and DynamoDB.

Needs: the aie-checkpoints table (Chapter 16), Bedrock access, and API_TOKEN in the
environment. Listens on 127.0.0.1 only. Cost: one model call per draft, plus tiny DynamoDB use.
"""
import os

import uvicorn
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from langgraph_checkpoint_aws import DynamoDBSaver

from aie import config
from aie.api import build_app
from aie.approval_graph import ApprovalState, wire_approval
from aie.lc_drafter import llm_drafter
from aie.live_runner import LiveRunner
from aie.models import chat

# [snip:live]
saver = DynamoDBSaver(table_name="aie-checkpoints", region_name=config.AWS_REGION,
                      ttl_seconds=24 * 3600)
graph = wire_approval(StateGraph(ApprovalState), START, END, llm_drafter(chat("smart")),
                      interrupt, ticket_path=config.OUT_DIR / "ch30_live_tickets.jsonl"
                      ).compile(checkpointer=saver)
# [/snip]

app = build_app(LiveRunner(graph), os.environ["API_TOKEN"])

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
