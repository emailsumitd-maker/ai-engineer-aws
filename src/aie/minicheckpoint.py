"""Checkpoints, pause (interrupt) and time travel for the MiniGraph. For learning only.

LangGraph does this with a checkpointer, `interrupt()` and `Command(resume=...)`. This file
copies the BEHAVIOUR on one thread so you can run and test it offline:

* after every node, the state and the NEXT node are saved as a checkpoint;
* a node can call interrupt(payload): the run stops, the paused state is saved, and the caller
  gets the payload back; resuming re-runs that node FROM ITS START and interrupt() now
  returns the answer;
* history, replay from an old checkpoint, and update_state (a human edits the state).

Limits (real LangGraph has none of these): one interrupt per node, no Send, no parallel steps.
"""
import copy
import json
from pathlib import Path

from .minigraph import END, START, MiniGraph, StepLimitError

_UNSET = object()
_ACTIVE: list = []


class Interrupted(Exception):
    def __init__(self, payload):
        super().__init__("paused")
        self.payload = payload


# [snip:interrupt]
def interrupt(payload):
    """Pause the run (first time) or return the human's answer (when resumed)."""
    ctx = _ACTIVE[-1]
    if ctx["resume"] is not _UNSET:
        value, ctx["resume"] = ctx["resume"], _UNSET
        return value
    raise Interrupted(payload)
# [/snip]


# [snip:saver]
class Saver:
    """Keeps checkpoints per thread. Give it a path and they survive a restart (JSON file)."""

    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.threads: dict = {}
        if self.path and self.path.exists():
            self.threads = json.loads(self.path.read_text(encoding="utf-8"))

    def put(self, thread: str, state: dict, next_node: str, source: str) -> dict:
        history = self.threads.setdefault(thread, [])
        cp = {"id": f"{thread}-{len(history) + 1:03d}", "state": copy.deepcopy(state),
              "next": next_node, "source": source}
        history.append(cp)
        if self.path:
            self.path.write_text(json.dumps(self.threads, indent=1), encoding="utf-8")
        return cp

    def latest(self, thread: str) -> dict:
        return self.threads[thread][-1]
# [/snip]

    def get(self, thread: str, checkpoint_id: str) -> dict:
        return next(c for c in self.threads[thread] if c["id"] == checkpoint_id)

    def history(self, thread: str) -> list:
        return list(reversed(self.threads.get(thread, [])))      # newest first, as LangGraph


class CheckpointGraph(MiniGraph):
    def __init__(self, schema, saver: Saver):
        super().__init__(schema)
        self.saver = saver

    def get_state(self, thread: str) -> dict:
        return self.saver.latest(thread)

    def get_state_history(self, thread: str) -> list:
        return self.saver.history(thread)

    def update_state(self, thread: str, values: dict, checkpoint_id: str = None) -> dict:
        """A new checkpoint with `values` merged in (through the reducers). Old ones stay."""
        base = (self.saver.get(thread, checkpoint_id) if checkpoint_id
                else self.saver.latest(thread))
        return self.saver.put(thread, self._merge(base["state"], values), base["next"],
                              "update_state")

    def run(self, thread: str, input=None, resume=_UNSET, checkpoint_id: str = None,
            max_steps: int = 25) -> dict:
        """input given: start a new run. input None: continue from the latest (or a given)
        checkpoint, passing `resume` to the node that was paused."""
        if input is not None:
            state = dict(input)
            current = self._next(START, state)
            self.saver.put(thread, state, current, "input")
        else:
            cp = (self.saver.get(thread, checkpoint_id) if checkpoint_id
                  else self.saver.latest(thread))
            state, current = copy.deepcopy(cp["state"]), cp["next"]
        steps = 0
        # [snip:resume]
        while current != END:
            steps += 1
            if steps > max_steps:
                raise StepLimitError(f"more than {max_steps} steps; last node {current!r}")
            if isinstance(current, list):
                raise NotImplementedError("CheckpointGraph does not support Send")
            _ACTIVE.append({"resume": resume})
            resume = _UNSET
            try:
                update = self.nodes[current](state)
            except Interrupted as paused:
                self.saver.put(thread, state, current, "interrupt")
                return {**state, "__interrupt__": [paused.payload]}
            finally:
                _ACTIVE.pop()
            state = self._merge(state, update)
            node = current
            current = self._next(current, state)
            self.saver.put(thread, state, current, node)
        return state
        # [/snip]
