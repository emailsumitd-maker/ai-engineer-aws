"""The CVE triage workflow as plain node functions plus a wiring function.

Nodes are ordinary functions: state in, partial update out. They know nothing about LangGraph,
so every one can be tested without a model. `wire` connects them on ANY builder with the
LangGraph-style methods (add_node, add_edge, add_conditional_edges): the real StateGraph or
the learning MiniGraph.
"""
from operator import add
from typing import Annotated, Optional, TypedDict

from .data import dossier
from .decision import check_decision, policy_priority
from .tickets import open_ticket

MAX_DRAFTS = 3


# [snip:state]
class TriageState(TypedDict, total=False):
    cve_id: str
    evidence: dict
    decision: Optional[dict]
    problems: list
    drafts: int
    status: str
    ticket: Optional[dict]
    log: Annotated[list, add]          # the reducer: new entries are APPENDED, not replaced
# [/snip]


def gather(state: dict) -> dict:
    ev = dossier(state["cve_id"])
    return {"evidence": ev, "drafts": 0, "problems": [],
            "log": [f"gathered evidence ({ev['data_source']} data)"]}


def make_draft_node(drafter):
    """drafter(evidence, problems) -> decision dict. A model in production, a stub in tests."""
    def draft(state: dict) -> dict:
        decision = drafter(state["evidence"], state.get("problems", []))
        n = state.get("drafts", 0) + 1
        return {"decision": decision, "drafts": n,
                "log": [f"draft {n}: priority={decision.get('priority')}"]}
    return draft


# [snip:check]
def check(state: dict) -> dict:
    from .decision import TriageDecision
    try:
        decision = TriageDecision(**state["decision"])
    except Exception as exc:                              # an invalid shape is a problem
        return {"problems": [f"invalid decision: {str(exc)[:120]}"],
                "log": ["check: invalid decision"]}
    problems = check_decision(decision, state["evidence"])
    return {"problems": problems, "log": [f"check: {len(problems)} problem(s)"]}
# [/snip]


# [snip:route]
def route_after_check(state: dict) -> str:
    if not state.get("problems"):
        return "finalize"
    return "draft" if state.get("drafts", 0) < MAX_DRAFTS else "escalate"
# [/snip]


def make_finalize_node(ticket_path=None):
    def finalize(state: dict) -> dict:
        d = state["decision"]
        ticket = open_ticket(d["cve_id"], d["priority"], d["summary"], path=ticket_path)
        return {"ticket": ticket, "status": "ticketed", "log": [f"ticket {ticket['ticket']}"]}
    return finalize


def escalate(state: dict) -> dict:
    return {"status": "escalated",
            "log": [f"escalated to a human after {state.get('drafts', 0)} drafts: "
                    f"{'; '.join(state.get('problems', []))[:160]}"]}


# [snip:wire]
def wire(builder, start, end, drafter, ticket_path=None):
    """Connect the nodes. Returns the builder (call .compile() yourself)."""
    builder.add_node("gather", gather)
    builder.add_node("draft", make_draft_node(drafter))
    builder.add_node("check", check)
    builder.add_node("finalize", make_finalize_node(ticket_path))
    builder.add_node("escalate", escalate)
    builder.add_edge(start, "gather")
    builder.add_edge("gather", "draft")
    builder.add_edge("draft", "check")
    builder.add_conditional_edges("check", route_after_check,
                                  {"finalize": "finalize", "draft": "draft",
                                   "escalate": "escalate"})
    builder.add_edge("finalize", end)
    builder.add_edge("escalate", end)
    return builder
# [/snip]


# --- stand-in drafters (no model) -------------------------------------------------------

def rule_drafter(evidence: dict, problems: list) -> dict:
    """Follows the policy exactly. Stands in for a perfect model."""
    priority, why = policy_priority(evidence)
    return {"cve_id": evidence["cve_id"], "priority": priority, "summary": why,
            "reasons": [{"fact": why, "source": "kev_lookup"}], "missing": [],
            "data_source": evidence["data_source"]}


def flawed_then_fixed_drafter(evidence: dict, problems: list) -> dict:
    """First draft ignores the policy; once problems are fed back it corrects itself."""
    decision = rule_drafter(evidence, problems)
    if not problems:
        decision["priority"] = "low"
    return decision


def always_wrong_drafter(evidence: dict, problems: list) -> dict:
    decision = rule_drafter(evidence, problems)
    decision["priority"] = "low" if decision["priority"] != "low" else "urgent"
    return decision
