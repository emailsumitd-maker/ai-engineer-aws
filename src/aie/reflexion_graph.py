"""Reflexion as a graph: generate, check (code), reflect, and loop with a limit.

Same style as triage_graph.py: plain node functions and a wire() that works on MiniGraph and
on LangGraph's StateGraph.
"""
from operator import add
from typing import Annotated, Optional, TypedDict

from .data import dossier
from .decision import TriageDecision, check_decision
from .reflexion import LessonMemory, reflect

MAX_TRIES = 3


# [snip:state]
class ReflexState(TypedDict, total=False):
    cve_id: str
    evidence: dict
    hints: list                  # lessons in force for this task (memory + this task's own)
    decision: Optional[dict]
    problems: list
    tries: int
    status: str
    log: Annotated[list, add]
# [/snip]


def make_nodes(generate, memory: LessonMemory):
    def start(state: dict) -> dict:
        return {"evidence": dossier(state["cve_id"]), "hints": list(memory.lessons), "tries": 0,
                "problems": [], "log": [f"start with {len(memory.lessons)} remembered lesson(s)"]}

    def gen(state: dict) -> dict:
        n = state["tries"] + 1
        return {"decision": generate(state["evidence"], state["hints"]), "tries": n,
                "log": [f"attempt {n}"]}

    def check(state: dict) -> dict:
        try:
            problems = check_decision(TriageDecision(**state["decision"]), state["evidence"])
        except Exception as exc:                          # an invalid shape is also a problem
            problems = [f"invalid decision: {str(exc)[:100]}"]
        return {"problems": problems, "log": [f"check: {len(problems)} problem(s)"]}

    def learn(state: dict) -> dict:
        lessons = reflect(state["problems"])
        saved = sum(memory.add(x) for x in lessons)           # the shared memory, for later tasks
        fresh = [x for x in lessons if x not in state["hints"]]
        return {"hints": state["hints"] + fresh, "log": [f"reflect: {saved} new lesson(s) saved"]}

    def done(state: dict) -> dict:
        return {"status": "passed", "log": [f"passed after {state['tries']} attempt(s)"]}

    def give_up(state: dict) -> dict:
        return {"status": "escalated", "log": ["limit reached: escalate to a human"]}

    return start, gen, check, learn, done, give_up


# [snip:route]
def route(state: dict) -> str:
    if not state.get("problems"):
        return "done"
    return "learn" if state["tries"] < MAX_TRIES else "give_up"
# [/snip]


# [snip:wire]
def wire_reflexion(builder, start, end, generate, memory):
    nodes = dict(zip(("start", "generate", "check", "learn", "done", "give_up"),
                     make_nodes(generate, memory)))
    for name, fn in nodes.items():
        builder.add_node(name, fn)
    builder.add_edge(start, "start")
    builder.add_edge("start", "generate")
    builder.add_edge("generate", "check")
    builder.add_conditional_edges("check", route, {"done": "done", "learn": "learn",
                                                   "give_up": "give_up"})
    builder.add_edge("learn", "generate")
    builder.add_edge("done", end)
    builder.add_edge("give_up", end)
    return builder
# [/snip]
