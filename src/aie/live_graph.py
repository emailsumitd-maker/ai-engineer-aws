"""Build the LIVE runner (LangGraph + Bedrock + DynamoDB checkpoints).

This is the wiring of Chapter 30's ch30/05_serve_live.py as a function, so the container can
choose it with RUNNER=live. Needs: the aie-checkpoints table, Bedrock access on the task role.
"""
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from langgraph_checkpoint_aws import DynamoDBSaver

from . import config
from .approval_graph import ApprovalState, wire_approval
from .lc_drafter import llm_drafter
from .live_runner import LiveRunner
from .models import chat


def build_live_runner() -> LiveRunner:
    saver = DynamoDBSaver(table_name="aie-checkpoints", region_name=config.AWS_REGION,
                          ttl_seconds=24 * 3600)
    graph = wire_approval(StateGraph(ApprovalState), START, END, llm_drafter(chat("smart")),
                          interrupt, ticket_path="/tmp/tickets.jsonl").compile(checkpointer=saver)
    return LiveRunner(graph)
