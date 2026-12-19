"""See, export and delete what the agent remembers about a person. Offline, with a stand-in store.

The stand-in has the same four methods a LangGraph store has (put, search, delete, and items with
a key, a value and a created_at), so the same MemoryAdmin works on the real one.
"""
import json
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from aie.audit import AuditLog, verify
from aie.governance import MemoryAdmin, to_json

NOW = datetime(2026, 12, 19, tzinfo=timezone.utc)


class Store:
    def __init__(self):
        self.items = {}

    def put(self, ns, key, text, age_days):
        self.items[(ns, key)] = SimpleNamespace(
            key=key, value={"text": text}, created_at=NOW - timedelta(days=age_days))

    def search(self, ns, limit=10):
        return [v for (n, _), v in self.items.items() if n == ns][:limit]

    def delete(self, ns, key):
        del self.items[(ns, key)]


store = Store()
store.put(("dana", "notes"), "n1", "prefers short tickets", 10)
store.put(("dana", "notes"), "n2", "works the night shift", 200)
store.put(("raj", "notes"), "n1", "uses the EU region", 5)
log_path = Path(tempfile.mkdtemp()) / "audit.jsonl"
admin = MemoryAdmin(store, AuditLog(log_path), clock=lambda: NOW)

print("1. Dana asks: what do you remember about me?")
print(to_json(admin.export("dana", actor="dana")))
print("\n2. A retention job removes notes older than 90 days:", admin.sweep("dana", 90), "deleted")
print("3. Dana deletes one note:", admin.forget("dana", "n1", actor="dana"))
print("   deleting it again:", admin.forget("dana", "n1", actor="dana"))
print("4. Raj's notes untouched:", [n.value["text"] for n in store.search(("raj", "notes"))])

print("\nThe audit log (what an auditor sees):")
for line in log_path.read_text().splitlines():
    record = json.loads(line)
    print("  ", {k: v for k, v in record.items() if k not in ("ts", "prev", "hash")})
print("chain intact:", verify(log_path)[0])
