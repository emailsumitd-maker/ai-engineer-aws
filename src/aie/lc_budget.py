"""Connect LangChain model calls to the course budget guard."""
from langchain_core.callbacks import BaseCallbackHandler

from .guard import BUDGET


# [snip:cb]
class BudgetCallback(BaseCallbackHandler):
    """Counts every chat-model call and its tokens; stops the run when a limit is hit."""

    raise_error = True  # let BudgetExceeded stop the program instead of being swallowed

    def on_chat_model_start(self, serialized, messages, **kwargs):
        BUDGET.before_call()

    def on_llm_end(self, response, **kwargs):
        tokens_in = tokens_out = 0
        for generations in response.generations:
            for gen in generations:
                usage = getattr(getattr(gen, "message", None), "usage_metadata", None) or {}
                tokens_in += usage.get("input_tokens", 0)
                tokens_out += usage.get("output_tokens", 0)
        BUDGET.after_call(tokens_in, tokens_out, "langchain")
# [/snip]
