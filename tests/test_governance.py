from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

from aie.audit import AuditLog, verify
from aie.governance import (MemoryAdmin, check_register, load_register, pseudonym,
                            review_quality)

NOW = datetime(2026, 12, 19, tzinfo=timezone.utc)


class FakeStore:
    """The few methods of a LangGraph store the admin uses."""

    def __init__(self):
        self.items = {}

    def put(self, ns, key, text, age_days=0):
        self.items[(ns, key)] = SimpleNamespace(
            key=key, value={"text": text}, created_at=NOW - timedelta(days=age_days))

    def search(self, ns, limit=10):
        return [v for (n, _), v in self.items.items() if n == ns][:limit]

    def delete(self, ns, key):
        del self.items[(ns, key)]


def make(tmp_path):
    store = FakeStore()
    store.put(("dana", "notes"), "n1", "prefers short tickets", age_days=10)
    store.put(("dana", "notes"), "n2", "works the night shift", age_days=200)
    store.put(("raj", "notes"), "n1", "uses the EU region", age_days=5)
    audit = AuditLog(tmp_path / "audit.jsonl")
    return store, audit, MemoryAdmin(store, audit, clock=lambda: NOW)


def test_export_returns_only_that_persons_notes(tmp_path):
    store, audit, admin = make(tmp_path)
    out = admin.export("dana", actor="dana")
    assert {n["key"] for n in out} == {"n1", "n2"} and "raj" not in str(out)


def test_forget_one_and_all_and_unknown_key(tmp_path):
    store, audit, admin = make(tmp_path)
    assert admin.forget("dana", "n1", "dana") is True
    assert admin.forget("dana", "n1", "dana") is False
    assert admin.forget_all("dana", "dana") == 1
    assert len(store.search(("raj", "notes"))) == 1


def test_sweep_deletes_only_old_notes(tmp_path):
    store, audit, admin = make(tmp_path)
    assert admin.sweep("dana", max_age_days=90) == 1
    assert [n.key for n in store.search(("dana", "notes"))] == ["n1"]


def test_audit_log_never_holds_note_text_or_the_plain_user_id(tmp_path):
    store, audit, admin = make(tmp_path)
    admin.export("dana", "dana")
    admin.forget_all("dana", "dana")
    text = (tmp_path / "audit.jsonl").read_text()
    assert "short tickets" not in text and "night shift" not in text and '"dana"' not in text.replace(
        '"actor": "dana"', "")
    assert pseudonym("dana") in text
    assert verify(tmp_path / "audit.jsonl")[0] is True


def entry():
    return load_register(__import__("pathlib").Path(__file__).parents[1]
                         / "docs" / "ai_register_example.yaml")


def test_the_example_register_entry_is_complete():
    v = check_register(entry(), today=date(2026, 12, 19))
    assert v == {"errors": [], "warnings": []}


def test_register_flags_missing_oversight_overdue_review_and_old_evaluation():
    e = entry()
    e["human_oversight"] = ""
    e["next_review"] = "2026-06-01"
    e["evaluation"] = {"date": "2026-01-01"}
    v = check_register(e, today=date(2026, 12, 19))
    assert any("human oversight" in x or "human_oversight" in x for x in v["errors"])
    assert any("overdue" in w for w in v["warnings"])
    assert any("six months" in w for w in v["warnings"])


def test_register_needs_retention_for_personal_data():
    e = entry()
    del e["retention"]
    assert any("retention" in w for w in check_register(e, date(2026, 12, 19))["warnings"])


def test_review_quality_tells_careful_from_rubber_stamp():
    careful = [{"approved": i % 4 != 0, "seconds": 40 + i} for i in range(40)]
    stamp = [{"approved": True, "seconds": 1.5} for _ in range(40)]
    assert "no sign" in review_quality(careful)["verdict"]
    assert "rubber-stamping" in review_quality(stamp)["verdict"]
    assert review_quality([])["n"] == 0
