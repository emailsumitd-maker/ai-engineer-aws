"""Two specialists and a supervisor, as plain functions, with a meter for what each one SEES.

Why split the work: a specialist can read a lot (raw records, many notes) and hand back only a
short, structured summary. The supervisor's context stays small. The Meter counts how many
(estimated) tokens each agent reads, so the saving is a number, not a feeling.

The "model" parts are stand-ins here (plain rules) so everything runs offline. In
lc_multi.py the same split is built from real agents.
"""
import json
from dataclasses import dataclass, field

from .data import dossier
from .decision import policy_priority
from .embedcache import estimate_tokens
from .retrieval import hybrid_search


@dataclass
# [snip:meter]
class Meter:
    reads: dict = field(default_factory=dict)       # agent -> estimated tokens it read
    calls: dict = field(default_factory=dict)       # agent -> number of (model) calls

    def see(self, agent: str, *texts: str) -> None:
        self.reads[agent] = self.reads.get(agent, 0) + estimate_tokens(list(texts))
        self.calls[agent] = self.calls.get(agent, 0) + 1
# [/snip]


# [snip:intel]
def intel_specialist(cve_id: str, meter: Meter) -> dict:
    """Reads the whole dossier; returns six facts."""
    ev = dossier(cve_id)
    meter.see("intel", json.dumps(ev))
    record = ev.get("record") or {}
    return {"cve_id": ev["cve_id"], "in_kev": ev["in_kev"],
            "epss": (ev["epss"] or {}).get("score"),
            "product": (record.get("products") or ["unknown"])[0],
            "cwes": record.get("cwes", []),
            "what": (record.get("description") or "no record")[:120]}
# [/snip]


def hunt_specialist(cve_id: str, intel: dict, meter: Meter, vec, kw, k: int = 5) -> dict:
    """Searches the notes and reads the top results in full; returns ids and one line each."""
    query = f"{intel['what']} {' '.join(intel['cwes'])}"
    hits = hybrid_search(vec, kw, query, k=k)
    meter.see("hunt", *[h.text for h in hits])
    seen, leads = set(), []
    for h in hits:
        if h.doc_id not in seen:
            seen.add(h.doc_id)
            leads.append({"note": h.doc_id, "first_line": h.text.strip().splitlines()[0][:80]})
    return {"leads": leads[:3]}


# [snip:supervisor]
def supervisor_brief(cve_id: str, meter: Meter, vec, kw, subagents: bool = True) -> dict:
    """Builds the briefing. With subagents=False the supervisor reads the raw material itself,
    as a single agent with tools would."""
    intel = intel_specialist(cve_id, meter)
    hunt = hunt_specialist(cve_id, intel, meter, vec, kw)
    if subagents:
        meter.see("supervisor", json.dumps(intel), json.dumps(hunt))
    else:
        meter.see("supervisor", json.dumps(dossier(cve_id)), json.dumps(hunt),
                  *[h.text for h in hybrid_search(vec, kw, intel["what"], k=5)])
    priority, why = policy_priority(dossier(cve_id))
    return {"cve_id": cve_id, "priority": priority, "why": why, "intel": intel,
            "hunt_leads": [x["note"] for x in hunt["leads"]]}
# [/snip]
