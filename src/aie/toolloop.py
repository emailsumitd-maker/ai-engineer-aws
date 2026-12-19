"""The agent loop, written by hand: ask, run tools, return results, repeat."""
import json
from dataclasses import dataclass, field
from typing import Callable

from . import llm


@dataclass
class Tool:
    name: str
    description: str
    schema: dict
    fn: Callable[..., dict]

    def spec(self) -> dict:
        return {"toolSpec": {"name": self.name, "description": self.description,
                             "inputSchema": {"json": self.schema}}}


@dataclass
class AgentResult:
    answer: str
    stopped: str                      # 'end_turn', 'max_steps', 'max_tokens', ...
    steps: int
    trace: list = field(default_factory=list)
    messages: list = field(default_factory=list)


def run_tool(tool: Tool | None, name: str, args: dict, max_chars: int = 3000):
    """Run one tool safely. Returns (status, text). Never raises."""
    if tool is None:
        return "error", json.dumps({"error": f"No tool named '{name}'."})
    try:
        text = json.dumps(tool.fn(**args), ensure_ascii=False, default=str)
        status = "success"
    except Exception as exc:  # noqa: BLE001 - the model should see the problem
        text, status = json.dumps({"error": f"{type(exc).__name__}: {exc}"}), "error"
    if len(text) > max_chars:
        text = json.dumps({"truncated": True, "text": text[:max_chars]})
    return status, text


def run_agent(question: str, tools: list, *, system: str = "", tier: str = "smart",
              model=None, max_steps: int = 6, runtime=None, verbose: bool = False) -> AgentResult:
    by_name = {t.name: t for t in tools}
    specs = [t.spec() for t in tools]
    messages = [llm.user(question)]
    trace = []
    # [snip:loop]
    for step in range(1, max_steps + 1):
        reply = llm.converse(messages, system=system, tier=tier, model=model, tools=specs,
                             runtime=runtime, max_tokens=1000, label=f"agent step {step}")
        message = reply["output"]["message"]
        messages.append(message)
        calls = llm.tool_uses(reply)
        if reply["stopReason"] != "tool_use" or not calls:
            return AgentResult(llm.text_of(reply), reply["stopReason"], step, trace, messages)
        results = []
        for call in calls:  # the model may ask for several tools at once
            status, text = run_tool(by_name.get(call["name"]), call["name"], call["input"])
            trace.append((step, call["name"], call["input"], status))
            if verbose:
                print(f"  step {step}: {call['name']}({call['input']}) -> {status}")
            results.append({"toolResult": {"toolUseId": call["toolUseId"],
                                           "content": [{"text": text}], "status": status}})
        messages.append({"role": "user", "content": results})  # all results in ONE message
    # [/snip]
    return AgentResult("(stopped: step limit reached)", "max_steps", max_steps, trace, messages)
