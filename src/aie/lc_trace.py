"""Record every model and tool call of a LangChain / LangGraph run as spans.

A callback handler is told when each call STARTS and ENDS (with a run_id and a parent_run_id),
so spans are opened and closed by hand with Tracer.begin / Tracer.end. Pass it in the run's
config:  agent.invoke(inputs, {"callbacks": [SpanHandler(tracer)]}).
Token counts come from the answer message's usage_metadata (input_tokens, output_tokens), which
chat models in LangChain 1.x fill in. Prompt TEXT is not recorded: it can hold private data.
"""
from langchain_core.callbacks import BaseCallbackHandler


class SpanHandler(BaseCallbackHandler):
    def __init__(self, tracer, model_name: str = "unknown"):
        self.tracer, self.model_name = tracer, model_name
        self.open: dict = {}                               # run_id -> span record

    # [snip:begin_end]
    def _begin(self, run_id, parent_run_id, name, **attrs):
        parent = self.open.get(parent_run_id)
        self.open[run_id] = self.tracer.begin(name, parent=parent["span_id"] if parent else None,
                                              **attrs)
        if parent:
            self.open[run_id]["trace_id"] = parent["trace_id"]

    def _end(self, run_id, error=None, **attrs):
        record = self.open.pop(run_id, None)
        if record:
            record["attrs"].update(attrs)
            self.tracer.end(record, error)
    # [/snip]

    # [snip:model_hooks]
    def on_chat_model_start(self, serialized, messages, *, run_id, parent_run_id=None, **kw):
        self._begin(run_id, parent_run_id, "model_call",
                    **{"gen_ai.request.model": self.model_name})

    def on_llm_end(self, response, *, run_id, **kw):
        usage = {}
        try:
            usage = response.generations[0][0].message.usage_metadata or {}
        except (AttributeError, IndexError):
            pass
        self._end(run_id, **{"gen_ai.usage.input_tokens": usage.get("input_tokens", 0),
                             "gen_ai.usage.output_tokens": usage.get("output_tokens", 0)})
    # [/snip]

    def on_llm_error(self, error, *, run_id, **kw):
        self._end(run_id, error)

    def on_tool_start(self, serialized, input_str, *, run_id, parent_run_id=None, **kw):
        self._begin(run_id, parent_run_id, "tool_call", tool=(serialized or {}).get("name", "?"))

    def on_tool_end(self, output, *, run_id, **kw):
        self._end(run_id)

    def on_tool_error(self, error, *, run_id, **kw):
        self._end(run_id, error)
