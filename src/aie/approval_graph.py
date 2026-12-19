"""The triage graph with a human approval step before an urgent or high ticket is opened.

Same pieces as triage_graph.py plus: an `approve` node that pauses, and a `finalize` node that
is safe to run twice (it looks for an existing ticket for the CVE first).
`interrupt_fn` is injected: aie.minicheckpoint.interrupt offline, langgraph.types.interrupt live.
"""
import json
from pathlib import Path
from typing import Optional

from . import config
from .tickets import open_ticket
from .triage_graph import (MAX_DRAFTS, TriageState, check, escalate, gather,
                           make_draft_node)

NEEDS_APPROVAL = ("urgent", "high")


class ApprovalState(TriageState, total=False):
    approved: Optional[bool]
    approver: Optional[str]


# [snip:approve]
def make_approve_node(interrupt_fn):
    def approve(state: dict) -> dict:
        d = state["decision"]
        if d["priority"] not in NEEDS_APPROVAL:
            return {"approved": True, "approver": "auto", "log": ["approval not needed"]}
        # Everything above this line runs AGAIN when the run is resumed, so it must be
        # cheap and side-effect free. The side effect (the ticket) comes later, in finalize.
        answer = interrupt_fn({"question": f"Open a {d['priority']} ticket for {d['cve_id']}?",
                               "summary": d["summary"], "reasons": d.get("reasons", [])})
        ok = bool(answer.get("approved"))
        who = str(answer.get("by", "unknown"))
        return {"approved": ok, "approver": who,
                "log": [f"{'approved' if ok else 'rejected'} by {who}"]}
    return approve
# [/snip]


def route_after_check(state: dict) -> str:
    if not state.get("problems"):
        return "approve"
    return "draft" if state.get("drafts", 0) < MAX_DRAFTS else "escalate"


def route_after_approve(state: dict) -> str:
    return "finalize" if state.get("approved") else "rejected"


# [snip:once]
def find_ticket(cve_id: str, path) -> Optional[dict]:
    path = Path(path or config.OUT_DIR / "tickets.jsonl")
    if not path.exists():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        ticket = json.loads(line)
        if ticket["cve_id"] == cve_id:
            return ticket
    return None


def make_finalize_once_node(ticket_path=None):
    def finalize(state: dict) -> dict:
        d = state["decision"]
        existing = find_ticket(d["cve_id"], ticket_path)
        if existing:                                   # a repeat run: reuse, do not duplicate
            return {"ticket": existing, "status": "ticketed",
                    "log": [f"ticket {existing['ticket']} already existed"]}
        ticket = open_ticket(d["cve_id"], d["priority"], d["summary"], path=ticket_path)
        return {"ticket": ticket, "status": "ticketed", "log": [f"ticket {ticket['ticket']}"]}
    return finalize
# [/snip]


def rejected(state: dict) -> dict:
    return {"status": "rejected", "log": [f"no ticket: {state.get('approver')} said no"]}


# [snip:wire]
def wire_approval(builder, start, end, drafter, interrupt_fn, ticket_path=None):
    builder.add_node("gather", gather)
    builder.add_node("draft", make_draft_node(drafter))
    builder.add_node("check", check)
    builder.add_node("approve", make_approve_node(interrupt_fn))
    builder.add_node("finalize", make_finalize_once_node(ticket_path))
    builder.add_node("escalate", escalate)
    builder.add_node("rejected", rejected)
    builder.add_edge(start, "gather")
    builder.add_edge("gather", "draft")
    builder.add_edge("draft", "check")
    builder.add_conditional_edges("check", route_after_check,
                                  {"approve": "approve", "draft": "draft",
                                   "escalate": "escalate"})
    builder.add_conditional_edges("approve", route_after_approve,
                                  {"finalize": "finalize", "rejected": "rejected"})
    for last in ("finalize", "escalate", "rejected"):
        builder.add_edge(last, end)
    return builder
# [/snip]
