"""A pretend ticketing system: appends to outputs/tickets.jsonl. Safe to practise on."""
import json
import re
from pathlib import Path

from . import config

PRIORITIES = ("urgent", "high", "normal", "low")


def open_ticket(cve_id: str, priority: str, note: str, path=None) -> dict:
    """Create a ticket. Validates input, then appends one line. Returns the ticket."""
    if not re.fullmatch(r"CVE-\d{4}-\d{4,}", cve_id):
        raise ValueError(f"'{cve_id}' is not a valid CVE ID")
    if priority not in PRIORITIES:
        raise ValueError(f"priority must be one of {PRIORITIES}")
    path = Path(path or config.OUT_DIR / "tickets.jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    n = sum(1 for _ in path.open(encoding="utf-8")) + 1 if path.exists() else 1
    ticket = {"ticket": f"SEC-{n:04d}", "cve_id": cve_id, "priority": priority,
              "note": note[:500]}
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(ticket) + "\n")
    return ticket
