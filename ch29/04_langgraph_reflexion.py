"""Reflexion on REAL LangGraph with a model as the generator. Needs Bedrock.

Cost: one model call per attempt; the lessons are written by code, so no extra calls.
"""
from langgraph.graph import END, START, StateGraph

from aie.guard import BUDGET
from aie.lc_reflect import llm_generator
from aie.models import chat
from aie.reflexion import LessonMemory
from aie.reflexion_graph import ReflexState, wire_reflexion

# [snip:build]
memory = LessonMemory()
graph = wire_reflexion(StateGraph(ReflexState), START, END, llm_generator(chat("smart")),
                       memory).compile()
for cve in ("CVE-2099-0001", "CVE-2099-0003"):
    out = graph.invoke({"cve_id": cve}, config={"recursion_limit": 25})
    print(cve, out["status"], "after", out["tries"], "attempt(s)")
print(BUDGET.summary())
# [/snip]
