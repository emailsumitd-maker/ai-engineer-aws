"""LangChain tools over the data pack. Read-only, validated, small outputs."""
import re

from langchain.tools import tool
from pydantic import BaseModel, Field

from . import cve_tools
from .data import data_dir, load_attack

CVE_PATTERN = r"^CVE-\d{4}-\d{4,}$"


# [snip:kev]
class CveArgs(BaseModel):
    cve_id: str = Field(description="A CVE ID such as CVE-2021-44228", pattern=CVE_PATTERN)


@tool(args_schema=CveArgs)
def kev_lookup(cve_id: str) -> dict:
    """Check whether a CVE is in the CISA Known Exploited Vulnerabilities catalogue.

    Returns in_kev (true or false). If true, also the date added, the due date and
    whether ransomware use is known. Use this to answer 'is it exploited now?'.
    """
    return cve_tools.kev_lookup(cve_id)
# [/snip]


@tool(args_schema=CveArgs)
def epss_lookup(cve_id: str) -> dict:
    """Get the EPSS score: the probability (0 to 1) that a CVE is exploited in the next
    30 days, and its percentile. Use this to answer 'how likely is exploitation soon?'.
    """
    return cve_tools.epss_lookup(cve_id)


@tool(args_schema=CveArgs)
def cve_record(cve_id: str) -> dict:
    """Get the official CVE record: description, affected products, weakness types (CWE),
    severity score and a few references. Use this to answer 'what is the flaw?'.
    """
    return cve_tools.cve_record(cve_id)


@tool
def attack_search(keywords: str, limit: int = 3) -> list:
    """Search MITRE ATT&CK techniques by keywords (for example 'powershell' or 'exploit
    public-facing'). Returns technique IDs, names, tactics and a short description.
    Use this to connect a flaw to how attackers use it.
    """
    words = [w for w in re.split(r"\W+", keywords.lower()) if len(w) > 2]
    scored = []
    for t in load_attack(data_dir("auto") / "attack.json"):
        hay = f"{t['id']} {t['name']} {t['description']}".lower()
        score = sum(hay.count(w) for w in words)
        if score:
            scored.append((score, t))
    scored.sort(key=lambda x: -x[0])
    return [
        {"id": t["id"], "name": t["name"], "tactics": t["tactics"],
         "description": t["description"][:240]}
        for _, t in scored[: max(1, min(limit, 5))]
    ]


CVE_TOOLS = [kev_lookup, epss_lookup, cve_record, attack_search]
