"""The agent's typed decision, a deterministic policy, and a checker for the two."""
from typing import Literal

from pydantic import BaseModel, Field

Priority = Literal["urgent", "high", "normal", "low"]
Source = Literal["kev_lookup", "epss_lookup", "cve_record", "attack_search"]


# [snip:schema]
class Reason(BaseModel):
    fact: str = Field(description="One fact, quoted from a tool result")
    source: Source = Field(description="The tool the fact came from")


class TriageDecision(BaseModel):
    """What the analyst agent must return."""

    cve_id: str = Field(pattern=r"^CVE-\d{4}-\d{4,}$")
    priority: Priority
    summary: str = Field(max_length=300, description="Plain-language reasoning, 1-3 sentences")
    reasons: list[Reason] = Field(min_length=1)
    missing: list[str] = Field(default_factory=list, description="What could not be checked")
    data_source: Literal["raw", "sample"] = Field(description="'sample' = synthetic test data")
# [/snip]


# [snip:policy]
def policy_priority(d: dict) -> tuple:
    """Teaching policy. Input is a dossier() dict. Returns (priority, why).

    This is MY example rule, not an industry standard: replace it with your team's rule.
    """
    if d.get("in_kev"):
        return "urgent", "listed in CISA KEV"
    epss = (d.get("epss") or {}).get("score")
    cvss = ((d.get("record") or {}).get("cvss") or {}).get("score")
    if epss is not None and epss > 0.5:
        return "high", f"EPSS {epss:.2f} is above 0.5"
    if cvss is not None and cvss >= 9.0:
        return "high", f"CVSS {cvss} is critical"
    if epss is not None and epss < 0.05:
        return "low", f"EPSS {epss:.4f} is below 0.05 and it is not in KEV"
    return "normal", "no strong signal either way"
# [/snip]


# [snip:check]
def check_decision(decision: TriageDecision, d: dict) -> list:
    """Compare the model's decision with the evidence. Returns a list of problems (empty = ok)."""
    problems = []
    if decision.cve_id != d["cve_id"]:
        problems.append(f"decision is about {decision.cve_id}, evidence is for {d['cve_id']}")
    expected, why = policy_priority(d)
    if decision.priority != expected:
        problems.append(f"priority '{decision.priority}' but policy says '{expected}' ({why})")
    if decision.data_source != d["data_source"]:
        problems.append(
            f"data_source '{decision.data_source}' but evidence is '{d['data_source']}'")
    return problems
# [/snip]
