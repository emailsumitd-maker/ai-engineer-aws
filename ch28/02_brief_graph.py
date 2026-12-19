"""Briefings for four CVEs: specialists, a subgraph and a writer. Runs offline."""
from aie import config
from aie.brief_graph import BriefState, wire_brief
from aie.minigraph import END, START, MiniGraph
from aie.multiagent import Meter
from aie.ragkit import build
from aie.triage_graph import TriageState, rule_drafter, wire

tickets = config.OUT_DIR / "ch28_tickets.jsonl"
tickets.unlink(missing_ok=True)
_, vec, kw = build()
# [snip:run]
triage = wire(MiniGraph(TriageState), START, END, rule_drafter, ticket_path=tickets).compile()
meter = Meter()
graph = wire_brief(MiniGraph(BriefState), START, END, meter, vec, kw, triage).compile()

for cve in ("CVE-2099-0001", "CVE-2099-0003"):
    print(graph.invoke({"cve_id": cve})["briefing"], "\n")
# [/snip]
print("what each specialist read (estimated tokens):", meter.reads)
print("calls per specialist:", meter.calls)
