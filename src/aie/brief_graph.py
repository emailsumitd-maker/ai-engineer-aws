"""A briefing workflow: two specialists, then the triage graph as a SUBGRAPH, then a writer.

The triage graph has its own state (TriageState). We call it from inside a node and copy only
what we need back, the pattern for a subgraph whose state differs from the parent's. Same
wiring style as before: works on MiniGraph or on a real StateGraph.
"""
from typing import Optional, TypedDict

from .multiagent import Meter, hunt_specialist, intel_specialist


class BriefState(TypedDict, total=False):
    cve_id: str
    intel: dict
    hunt: dict
    triage: dict            # a small, copied-back summary of the subgraph's result
    briefing: str
    meter: Optional[object]


def make_intel(meter: Meter):
    def intel(state: dict) -> dict:
        return {"intel": intel_specialist(state["cve_id"], meter)}
    return intel


def make_hunt(meter: Meter, vec, kw):
    def hunt(state: dict) -> dict:
        return {"hunt": hunt_specialist(state["cve_id"], state["intel"], meter, vec, kw)}
    return hunt


# [snip:subgraph]
def make_triage(triage_graph):
    """Call a compiled graph with its OWN state and copy back only three fields."""
    def triage(state: dict) -> dict:
        out = triage_graph.invoke({"cve_id": state["cve_id"]})
        decision = out.get("decision") or {}
        return {"triage": {"status": out.get("status"), "priority": decision.get("priority"),
                           "ticket": (out.get("ticket") or {}).get("ticket")}}
    return triage
# [/snip]


def write_briefing(state: dict) -> dict:
    i, h, t = state["intel"], state["hunt"], state["triage"]
    leads = ", ".join(x["note"] for x in h["leads"]) or "none found"
    lines = [f"{i['cve_id']}: {t['priority']} priority ({t['status']}, ticket {t['ticket']})",
             f"  Product: {i['product']}. In KEV: {'yes' if i['in_kev'] else 'no'}. "
             f"EPSS: {i['epss']}.",
             f"  Flaw: {i['what']}",
             f"  Detection notes to read: {leads}"]
    return {"briefing": "\n".join(lines)}


# [snip:wire]
def wire_brief(builder, start, end, meter, vec, kw, triage_graph):
    builder.add_node("intel", make_intel(meter))
    builder.add_node("hunt", make_hunt(meter, vec, kw))
    builder.add_node("triage", make_triage(triage_graph))
    builder.add_node("write", write_briefing)
    builder.add_edge(start, "intel")
    builder.add_edge("intel", "hunt")
    builder.add_edge("hunt", "triage")
    builder.add_edge("triage", "write")
    builder.add_edge("write", end)
    return builder
# [/snip]
