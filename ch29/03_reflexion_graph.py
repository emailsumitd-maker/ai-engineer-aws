"""The Reflexion loop as a graph, offline: the second task starts with the first one's lesson."""
from aie.minigraph import END, START, MiniGraph
from aie.reflexion import LessonMemory, stand_in_generator
from aie.reflexion_graph import ReflexState, wire_reflexion

# [snip:run]
memory = LessonMemory()
graph = wire_reflexion(MiniGraph(ReflexState), START, END, stand_in_generator, memory).compile()
for cve in ("CVE-2099-0001", "CVE-2099-0002"):
    out = graph.invoke({"cve_id": cve})
    print(cve, out["status"])
    print(*[f"   {line}" for line in out["log"]], sep="\n")
# [/snip]
