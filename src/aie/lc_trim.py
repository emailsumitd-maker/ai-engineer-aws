"""Middleware: trim the thread before each model call."""
from langchain.agents.middleware import before_model
from langchain_core.messages import RemoveMessage
from langgraph.graph.message import REMOVE_ALL_MESSAGES

from .lc_memory import trim_by_turns


# [snip:trimmw]
@before_model
def trim_thread(state, runtime):
    messages = state["messages"]
    kept = trim_by_turns(messages, keep_turns=4)
    if len(kept) == len(messages):
        return None                       # nothing to do
    return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES), *kept]}
# [/snip]
