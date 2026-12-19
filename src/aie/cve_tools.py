"""Three small, validated lookup tools over the data pack. Used from Chapter 6 onward."""
import re

from .data import dossier
from .toolloop import Tool

CVE_ID = re.compile(r"^CVE-\d{4}-\d{4,}$")
ID_SCHEMA = {
    "type": "object",
    "properties": {"cve_id": {"type": "string", "description": "A CVE ID like CVE-2021-44228"}},
    "required": ["cve_id"],
}


def _dossier(cve_id: str) -> dict:
    cve_id = str(cve_id).strip().upper()
    if not CVE_ID.match(cve_id):
        raise ValueError(f"'{cve_id}' is not a valid CVE ID (expected CVE-YYYY-NNNN).")
    return dossier(cve_id)


# [snip:tool]
def kev_lookup(cve_id: str) -> dict:
    d = _dossier(cve_id)
    if not d["in_kev"]:
        return {"cve_id": d["cve_id"], "in_kev": False, "data_source": d["data_source"]}
    k = d["kev"]
    return {
        "cve_id": d["cve_id"], "in_kev": True, "date_added": k["dateAdded"],
        "due_date": k["dueDate"], "ransomware_use": k["knownRansomwareCampaignUse"],
        "required_action": k["requiredAction"], "data_source": d["data_source"],
# [/snip]
    }


def epss_lookup(cve_id: str) -> dict:
    d = _dossier(cve_id)
    if d["epss"] is None:
        return {"cve_id": d["cve_id"], "epss": None, "note": "No EPSS score on file."}
    return {"cve_id": d["cve_id"], **d["epss"], "data_source": d["data_source"]}


def cve_record(cve_id: str) -> dict:
    d = _dossier(cve_id)
    if d["record"] is None:
        return {"cve_id": d["cve_id"], "record": None, "note": "Record not downloaded."}
    r = dict(d["record"])
    r["references"] = r["references"][:3]
    return r


CVE_TOOLS = [
    Tool("kev_lookup", "Is this CVE in the CISA Known Exploited Vulnerabilities catalogue? "
         "Returns date added, due date and ransomware use.", ID_SCHEMA, kev_lookup),
    Tool("epss_lookup", "Get the EPSS probability (0 to 1) that this CVE will be exploited "
         "in the next 30 days, and its percentile.", ID_SCHEMA, epss_lookup),
    Tool("cve_record", "Get the CVE record: description, affected products, weaknesses (CWE), "
         "severity score and references.", ID_SCHEMA, cve_record),
]
