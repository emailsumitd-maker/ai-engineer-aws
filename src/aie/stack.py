"""A standard middleware stack for the course agents. Order matters: first = outermost."""
from langchain.agents.middleware import (
    ModelCallLimitMiddleware,
    ModelRetryMiddleware,
    PIIMiddleware,
    SummarizationMiddleware,
    ToolCallLimitMiddleware,
    ToolRetryMiddleware,
)

from .lc_middleware import audit_tools, stop_if_over_budget
from .models import chat


# [snip:stack]
def standard_stack(*, summarise: bool = True) -> list:
    stack = [
        audit_tools,                                       # sees every tool call
        stop_if_over_budget,                               # graceful stop on budget
        ModelCallLimitMiddleware(run_limit=10),
        ToolCallLimitMiddleware(run_limit=15),
        ModelRetryMiddleware(max_retries=2),
        ToolRetryMiddleware(max_retries=1),
        PIIMiddleware("email", strategy="redact", apply_to_input=True),
    ]
    if summarise:
        stack.append(SummarizationMiddleware(
            model=chat("fast"), trigger=("tokens", 4000), keep=("messages", 8)))
    return stack
# [/snip]
