"""Three custom middleware: audit tool calls, pick a model per step, stop on budget."""
from langchain.agents.middleware import before_model, wrap_model_call, wrap_tool_call
from langchain_core.messages import AIMessage

from .audit import LOG
from .guard import BUDGET, BudgetExceeded
from .models import chat

FAST, SMART = chat("fast"), chat("smart")


# [snip:audit]
@wrap_tool_call
def audit_tools(request, handler):
    """Record every tool call and its outcome in the hash-chained audit log."""
    call = request.tool_call
    try:
        result = handler(request)
    except Exception as exc:  # noqa: BLE001 - log it, then let the error propagate
        LOG.append({"event": "tool_error", "tool": call["name"], "args": call["args"],
                    "error": str(exc)})
        raise
    LOG.append({"event": "tool", "tool": call["name"], "args": call["args"],
                "status": getattr(result, "status", "success")})
    return result
# [/snip]


# [snip:model]
@wrap_model_call
def cheap_planner_strong_writer(request, handler):
    """Use the fast model to choose tools, the smart model to write once results are in."""
    has_results = any(getattr(m, "type", "") == "tool" for m in request.messages)
    return handler(request.override(model=SMART if has_results else FAST))
# [/snip]


# [snip:budget]
@before_model(can_jump_to=["end"])
def stop_if_over_budget(state, runtime):
    """End the run politely, with a message, instead of crashing mid-answer."""
    try:
        BUDGET.before_call()
    except BudgetExceeded as exc:
        LOG.append({"event": "budget_stop", "reason": str(exc)})
        return {"messages": [AIMessage(content=f"Stopped by budget guard: {exc}")],
                "jump_to": "end"}
    return None
# [/snip]
