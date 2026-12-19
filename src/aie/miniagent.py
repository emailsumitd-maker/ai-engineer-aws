"""The agent loop as an explicit graph: a state, two nodes, one routing rule.

This is what create_agent builds for you. A scripted "model" stands in for Bedrock,
so every step can be printed and tested for free.
"""
import json

END = "__end__"


# [snip:state]
def new_state(question, system="Be brief."):
    """The whole state of an agent is one growing list of messages."""
    return {"messages": [{"role": "system", "content": system},
                         {"role": "user", "content": question}], "steps": 0}
# [/snip]


# [snip:nodes]
def model_node(state, model):
    """Ask the model. It answers with text, or with tool calls it wants run."""
    reply = model(state["messages"])
    return {"messages": state["messages"] + [reply], "steps": state["steps"] + 1}


def tools_node(state, tools):
    """Run every requested tool. Failures become text the model can read."""
    out = list(state["messages"])
    for call in state["messages"][-1]["tool_calls"]:
        try:
            result = tools[call["name"]](**call["args"])
        except Exception as err:  # noqa: BLE001
            result = {"error": f"{type(err).__name__}: {err}"}
        out.append({"role": "tool", "id": call["id"], "name": call["name"],
                    "content": json.dumps(result, default=str)})
    return {"messages": out, "steps": state["steps"]}
# [/snip]


# [snip:route]
def route(state, max_steps=6):
    """After the model speaks: run tools, or stop."""
    last = state["messages"][-1]
    if state["steps"] >= max_steps:
        return END                       # the brake: a loop must always be able to end
    return "tools" if last.get("tool_calls") else END
# [/snip]


# [snip:run]
def run(question, model, tools, max_steps=6):
    state = new_state(question)
    node = "model"
    while node != END:
        if node == "model":
            state = model_node(state, model)
            node = route(state, max_steps)
        else:
            state = tools_node(state, tools)
            node = "model"                # tools always hand back to the model
    return state
# [/snip]


def scripted(*replies):
    """A model that plays back replies in order, like FakeToolModel does."""
    it = iter(replies)
    return lambda messages: next(it)


def call(name, call_id="c1", **args):
    tool_call = {"id": call_id, "name": name, "args": args}
    return {"role": "assistant", "content": "", "tool_calls": [tool_call]}


def say(text):
    return {"role": "assistant", "content": text}
