"""A drafter that gets it wrong the first time. The loop feeds the problems back. Runs offline."""
from aie import config
from aie.minigraph import END, START, MiniGraph
from aie.triage_graph import (TriageState, always_wrong_drafter, flawed_then_fixed_drafter,
                              wire)

tickets = config.OUT_DIR / "ch25_tickets.jsonl"
tickets.unlink(missing_ok=True)

# [snip:repair]
for label, drafter in [("fixes itself", flawed_then_fixed_drafter),
                       ("never improves", always_wrong_drafter)]:
    graph = wire(MiniGraph(TriageState), START, END, drafter, ticket_path=tickets).compile()
    trace = []
    out = graph.invoke({"cve_id": "CVE-2099-0001"}, trace=trace)
    print(f"--- drafter that {label}: status={out['status']} drafts={out['drafts']}")
    for line in out["log"]:
        print("   ", line)
# [/snip]
