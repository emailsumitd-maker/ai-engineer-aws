"""A hash-chained JSON-lines audit log. Edits to past lines are detectable."""
import hashlib
import json
import time
from pathlib import Path

from . import config

GENESIS = "0" * 64


# [snip:chain]
def _hash(prev: str, body: dict) -> str:
    text = prev + json.dumps(body, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
# [/snip]


class AuditLog:
    def __init__(self, path=None, clock=time.time):
        self.path = Path(path or config.OUT_DIR / "audit.jsonl")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        self._last = self._read_last_hash()

    def _read_last_hash(self) -> str:
        if not self.path.exists() or not self.path.read_text(encoding="utf-8").strip():
            return GENESIS
        return json.loads(self.path.read_text(encoding="utf-8").splitlines()[-1])["hash"]

    # [snip:append]
    def append(self, event: dict) -> dict:
        body = {"ts": round(self.clock(), 3), **event}
        record = {**body, "prev": self._last, "hash": _hash(self._last, body)}
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        self._last = record["hash"]
        return record
    # [/snip]


# [snip:verify]
def verify(path) -> tuple:
    """Return (True, count) if the chain is intact, else (False, line_number_of_first_break)."""
    prev = GENESIS
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    for n, line in enumerate(lines, start=1):
        record = json.loads(line)
        claimed = record.pop("hash")
        if record.pop("prev") != prev or _hash(prev, record) != claimed:
            return False, n
        prev = claimed
    return True, len(lines)
# [/snip]


LOG = AuditLog()
