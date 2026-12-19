"""Triage many CVEs at once: plan, fan out one triage per CVE, then summarise.

Same style as triage_graph.py: plain node functions plus a wire() that works on any builder.
`triage` is a compiled triage graph (MiniGraph or LangGraph); here it is called inside a node,
the documented way to use a graph with a different state schema as part of another graph.
"""
import re
from operator import add
from typing import Annotated, TypedDict

CVE_ID = re.compile(r"^CVE-\d{4}-\d{4,}$")
MAX_BATCH = 25
ORDER = {"urgent": 0, "high": 1, "normal": 2, "low": 3}


# [snip:state]
class BatchState(TypedDict, total=False):
    cve_ids: list
    rejected: list
    results: Annotated[list, add]        # every triage_one appends its own entry here
    report: dict
# [/snip]


# [snip:plan]
def plan(state: dict) -> dict:
    """Validate, de-duplicate and cap the work list. Bad items are reported, not hidden."""
    good, rejected = [], []
    for raw in state.get("cve_ids", []):
        cve = str(raw).strip().upper()
        if not CVE_ID.match(cve):
            rejected.append({"item": str(raw)[:40], "why": "not a CVE id"})
        elif cve in good:
            continue
        elif len(good) >= MAX_BATCH:
            rejected.append({"item": cve, "why": f"over the batch limit of {MAX_BATCH}"})
        else:
            good.append(cve)
    return {"cve_ids": good, "rejected": rejected}
# [/snip]


# [snip:fan]
def make_fan_out(send_cls):
    def fan_out(state: dict):
        if not state["cve_ids"]:
            return "summarise"                      # nothing to do: skip straight to the report
        return [send_cls("triage_one", {"cve_id": c}) for c in state["cve_ids"]]
    return fan_out
# [/snip]


# [snip:one]
def make_triage_one(triage):
    def triage_one(state: dict) -> dict:
        out = triage.invoke({"cve_id": state["cve_id"]})
        decision = out.get("decision") or {}
        return {"results": [{"cve_id": state["cve_id"], "status": out.get("status"),
                            "priority": decision.get("priority"), "drafts": out.get("drafts", 0),
                            "ticket": (out.get("ticket") or {}).get("ticket"),
                            "problems": out.get("problems", [])}]}
    return triage_one
# [/snip]


def summarise(state: dict) -> dict:
    results = sorted(state.get("results", []),
                     key=lambda r: (ORDER.get(r["priority"], 9), r["cve_id"]))
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return {"report": {
        "ranked": [(r["cve_id"], r["priority"], r["ticket"]) for r in results],
        "status_counts": counts,
        "needs_human": [r["cve_id"] for r in results if r["status"] != "ticketed"],
        "total_drafts": sum(r["drafts"] for r in results),
        "rejected": state.get("rejected", []),
    }}


# [snip:wire]
def wire_batch(builder, start, end, send_cls, triage):
    builder.add_node("plan", plan)
    builder.add_node("triage_one", make_triage_one(triage))
    builder.add_node("summarise", summarise)
    builder.add_edge(start, "plan")
    builder.add_conditional_edges("plan", make_fan_out(send_cls))
    builder.add_edge("triage_one", "summarise")
    builder.add_edge("summarise", end)
    return builder
# [/snip]
