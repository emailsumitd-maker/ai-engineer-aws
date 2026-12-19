"""A tiny graph runner for learning. It is NOT LangGraph and does not replace it.

It follows the same ideas on one thread, one node at a time: a state dictionary, nodes that
return partial updates, reducers that merge updates, plain and conditional edges, and a step
limit. Use it to see what LangGraph does, run the logic offline, and test routing. The real
thing adds checkpoints, interrupts, parallel steps, streaming and more.
"""
from typing import Annotated, get_args, get_origin, get_type_hints

START, END = "__start__", "__end__"


class Send:
    """Run `node` with `arg` as ITS state. Return a list of them from a router to fan out."""

    def __init__(self, node: str, arg: dict):
        self.node, self.arg = node, arg


class StepLimitError(RuntimeError):
    """Raised when a run takes more steps than allowed (LangGraph has GraphRecursionError)."""


# [snip:reducers]
def reducers_from(schema) -> dict:
    """Read reducers from Annotated[...] hints, e.g. Annotated[list, operator.add]."""
    found = {}
    for key, hint in get_type_hints(schema, include_extras=True).items():
        if get_origin(hint) is Annotated and callable(get_args(hint)[1]):
            found[key] = get_args(hint)[1]
    return found
# [/snip]


def starts_empty(schema, key: str) -> bool:
    """A list-typed reducer channel starts as [] (as in LangGraph), not as 'missing'."""
    base = get_args(get_type_hints(schema, include_extras=True)[key])[0]
    return base is list or get_origin(base) is list


class MiniGraph:
    def __init__(self, schema):
        self.reducers = reducers_from(schema)
        self.empty = {k for k in self.reducers if starts_empty(schema, k)}
        self.nodes, self.edges, self.routers = {}, {}, {}

    def add_node(self, name, fn):
        self.nodes[name] = fn

    def add_edge(self, source, target):
        self.edges[source] = target

    def add_conditional_edges(self, source, path, path_map=None):
        self.routers[source] = (path, path_map)

    def compile(self):
        return self

    # [snip:merge]
    def _merge(self, state: dict, update: dict) -> dict:
        new = dict(state)
        for key, value in (update or {}).items():
            if key in self.reducers:
                old = state.get(key, [] if key in self.empty else None)
                new[key] = self.reducers[key](old, value)
            else:
                new[key] = value
        return new
    # [/snip]

    def _next(self, current: str, state: dict):
        if current in self.routers:
            path, path_map = self.routers[current]
            choice = path(state)
            if isinstance(choice, list):                 # a list of Send objects: fan out
                return choice
            return path_map[choice] if path_map else choice
        return self.edges[current]

    def _fan_out(self, sends: list, state: dict, trace: list) -> tuple:
        """Run every Send one after another (LangGraph runs them in parallel), merge each
        update, then continue from the node they all point to. Limit: one common target."""
        targets = {s.node for s in sends}
        if len(targets) != 1:
            raise ValueError("MiniGraph fan-out supports one target node only")
        for send in sends:
            update = self.nodes[send.node](dict(send.arg))
            if trace is not None:
                trace.append((send.node, dict(update or {})))
            state = self._merge(state, update)
        return state, self._next(targets.pop(), state)

    # [snip:loop]
    def invoke(self, state: dict, max_steps: int = 25, trace: list = None) -> dict:
        state = dict(state)
        current = self._next(START, state)
        steps = 0
        while current != END:
            steps += 1
            if steps > max_steps:
                raise StepLimitError(f"more than {max_steps} steps; last node was {current!r}")
            if isinstance(current, list):
                state, current = self._fan_out(current, state, trace)
                continue
            update = self.nodes[current](state)
            if trace is not None:
                trace.append((current, dict(update or {})))
            state = self._merge(state, update)
            current = self._next(current, state)
        return state
    # [/snip]
