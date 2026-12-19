"""Run the triage workflow on four sample CVEs with the offline MiniGraph. Runs offline."""
from aie import config
from aie.minigraph import END, START, MiniGraph
from aie.triage_graph import TriageState, rule_drafter, wire

tickets = config.OUT_DIR / "ch25_tickets.jsonl"
tickets.unlink(missing_ok=True)

# [snip:run]
graph = wire(MiniGraph(TriageState), START, END, rule_drafter, ticket_path=tickets).compile()
for cve in ("CVE-2099-0001", "CVE-2099-0002", "CVE-2099-0003", "CVE-2099-0004"):
    trace = []
    out = graph.invoke({"cve_id": cve}, trace=trace)
    path = " -> ".join(name for name, _ in trace)
    t = out["ticket"]
    print(f"{cve}  {out['status']:<9} {t['ticket']} {t['priority']:<6} path: {path}")
# [/snip]
print("\nLog of the last run (the 'log' channel APPENDS, because of its reducer):")
for line in out["log"]:
    print("  -", line)
