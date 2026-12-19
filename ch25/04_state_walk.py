"""Watch the state change node by node: which keys each node wrote, and how they merged."""
from aie import config
from aie.minigraph import END, START, MiniGraph
from aie.triage_graph import TriageState, flawed_then_fixed_drafter, wire

# [snip:walk]
trace = []
tickets = config.OUT_DIR / "ch25_walk_tickets.jsonl"
graph = wire(MiniGraph(TriageState), START, END, flawed_then_fixed_drafter,
             ticket_path=tickets).compile()
final = graph.invoke({"cve_id": "CVE-2099-0001"}, trace=trace)
for step, (node, update) in enumerate(trace, 1):
    shown = {k: (v if k in ("drafts", "status") else "...") for k, v in update.items()
             if k not in ("evidence", "decision", "ticket", "log")}
    print(f"{step}. {node:<9} wrote {sorted(update)}  {shown}")
print("log entries kept by the appending reducer:", len(final["log"]))
print("drafts counter (overwritten each time)  :", final["drafts"])
# [/snip]
