"""Permit and forbid rules, evaluated outside the agent. Runs offline.

The rules are plain data, the way a policy engine keeps them. Compare the idea with AgentCore
Policy, which evaluates rules like these at the Gateway before any tool call goes through.
"""
from aie.minipolicy import Request, Rule, evaluate

# [snip:rules]
RULES = [
    Rule("permit", "anyone may read facts",
         lambda r: r.tool in {"kev_lookup", "epss_lookup", "cve_record"}),
    Rule("permit", "analysts may open tickets",
         lambda r: r.tool == "open_ticket" and "analysts" in r.groups),
    Rule("forbid", "no urgent tickets without the approvers group",
         lambda r: r.tool == "open_ticket" and r.args.get("priority") == "urgent"
         and "approvers" not in r.groups),
    Rule("forbid", "no mail, ever",
         lambda r: r.tool == "send_email"),
]
# [/snip]

CASES = [
    ("a reader asks for EPSS", Request("ana", "epss_lookup", {"cve_id": "CVE-2099-0001"})),
    ("an analyst opens a high ticket", Request("ana", "open_ticket", {"priority": "high"},
                                               ("analysts",))),
    ("an analyst opens an urgent ticket", Request("ana", "open_ticket", {"priority": "urgent"},
                                                  ("analysts",))),
    ("an approver opens an urgent ticket", Request("raj", "open_ticket", {"priority": "urgent"},
                                                   ("analysts", "approvers"))),
    ("a stranger opens a ticket", Request("eve", "open_ticket", {"priority": "low"})),
    ("anyone sends mail", Request("raj", "send_email", {}, ("analysts", "approvers"))),
    ("a tool nobody described", Request("ana", "delete_all", {}, ("analysts",))),
]

# [snip:run]
for label, request in CASES:
    decision, why = evaluate(RULES, request)
    print(f"{label:<36} {decision:<5} {why}")
# [/snip]
