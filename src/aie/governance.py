"""Three small controls that make an agent accountable. Plain code, tested offline.

1. MemoryAdmin   - a person can see, export and delete what the agent remembers about them,
                   and old notes expire. Every action is written to the audit log WITHOUT the text.
2. check_register - every agent has a one-page entry: purpose, owner, data, oversight, review date.
3. review_quality - are the humans who approve really looking, or just pressing the button?
"""
import hashlib
import json
import statistics
from datetime import date, datetime, timezone

import yaml


def pseudonym(user_id: str) -> str:
    """A stable short label for a person, so the audit log need not hold their id."""
    return hashlib.sha256(user_id.encode("utf-8")).hexdigest()[:12]


# [snip:admin]
class MemoryAdmin:
    """Works on any store with search / delete (a LangGraph store has both)."""

    def __init__(self, store, audit, clock=None):
        self.store, self.audit = store, audit
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def _notes(self, user_id: str) -> list:
        return self.store.search((user_id, "notes"), limit=10000)

    def export(self, user_id: str, actor: str) -> list:
        """Everything held about this person, as plain data they can read."""
        notes = [{"key": n.key, "text": n.value["text"], "saved": n.created_at.isoformat()}
                 for n in self._notes(user_id)]
        self.audit.append({"action": "memory.export", "subject": pseudonym(user_id),
                           "actor": actor, "count": len(notes)})
        return notes
# [/snip]

# [snip:forget]
    def forget(self, user_id: str, key: str, actor: str) -> bool:
        keys = {n.key for n in self._notes(user_id)}
        if key not in keys:
            return False
        self.store.delete((user_id, "notes"), key)
        self.audit.append({"action": "memory.delete", "subject": pseudonym(user_id),
                           "actor": actor, "keys": [key]})
        return True

    def forget_all(self, user_id: str, actor: str) -> int:
        keys = [n.key for n in self._notes(user_id)]
        for key in keys:
            self.store.delete((user_id, "notes"), key)
        self.audit.append({"action": "memory.delete_all", "subject": pseudonym(user_id),
                           "actor": actor, "count": len(keys)})
        return len(keys)
# [/snip]

# [snip:sweep]
    def sweep(self, user_id: str, max_age_days: int) -> int:
        """Delete this person's notes older than the retention period."""
        now, old = self.clock(), []
        for n in self._notes(user_id):
            if (now - n.created_at).days >= max_age_days:
                old.append(n.key)
        for key in old:
            self.store.delete((user_id, "notes"), key)
        if old:
            self.audit.append({"action": "memory.expire", "subject": pseudonym(user_id),
                               "actor": "retention-job", "keys": old,
                               "max_age_days": max_age_days})
        return len(old)
# [/snip]


REGISTER_FIELDS = ("name", "purpose", "owner", "users", "model", "data_classes", "may_change",
                   "human_oversight", "known_limits", "evaluation", "last_review", "next_review",
                   "incident_contact")


# [snip:register]
def check_register(entry: dict, today: date = None) -> dict:
    """Return {'errors': [...], 'warnings': [...]} for one agent's register entry."""
    today = today or date.today()
    errors = [f"{f}: not filled in" for f in REGISTER_FIELDS
              if entry.get(f) in (None, "", [], {})]
    if entry.get("may_change") and not entry.get("human_oversight"):
        errors.append("the agent can change things but no human oversight is described")
    warnings = []
    nxt = entry.get("next_review")
    if nxt and today > _as_date(nxt):
        warnings.append(f"review was due {nxt}: it is overdue")
    ev = entry.get("evaluation") or {}
    if isinstance(ev, dict) and ev.get("date") and (today - _as_date(ev["date"])).days > 180:
        warnings.append("the evaluation is older than six months")
    if "personal" in [str(c).lower() for c in entry.get("data_classes") or []] \
            and not entry.get("retention"):
        warnings.append("personal data is used but no retention period is stated")
    return {"errors": errors, "warnings": warnings}
# [/snip]


def _as_date(value) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def load_register(path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


# [snip:review]
def review_quality(decisions: list, quick_seconds: float = 5.0) -> dict:
    """decisions: [{'approved': bool, 'seconds': float}, ...] from the approval log.

    A person who approves almost everything within seconds is not reviewing; the approval step
    then protects nothing, however good the button looks.
    """
    if not decisions:
        return {"n": 0, "verdict": "no decisions yet"}
    n = len(decisions)
    approved = sum(d["approved"] for d in decisions) / n
    median = statistics.median(d["seconds"] for d in decisions)
    quick = sum(d["seconds"] < quick_seconds for d in decisions) / n
    rubber = approved >= 0.95 and quick >= 0.8
    return {"n": n, "approved_pct": round(100 * approved, 1), "median_seconds": median,
            "quick_pct": round(100 * quick, 1),
            "verdict": "looks like rubber-stamping: sample some approvals and review the process"
            if rubber else "no sign of rubber-stamping in these numbers"}
# [/snip]


def to_json(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False, default=str)
