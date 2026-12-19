"""The audit chain accepts honest logs and detects edits and deletions."""
from aie.audit import AuditLog, verify


def make(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl", clock=lambda: 1.0)
    for i in range(4):
        log.append({"event": "tool", "name": "kev_lookup", "n": i})
    return log


def test_intact_log_verifies(tmp_path):
    make(tmp_path)
    assert verify(tmp_path / "audit.jsonl") == (True, 4)


def test_editing_a_past_line_is_detected(tmp_path):
    make(tmp_path)
    p = tmp_path / "audit.jsonl"
    p.write_text(p.read_text().replace('"n": 1', '"n": 9'))
    assert verify(p) == (False, 2)


def test_deleting_a_line_is_detected(tmp_path):
    make(tmp_path)
    p = tmp_path / "audit.jsonl"
    lines = p.read_text().splitlines()
    p.write_text("\n".join(lines[:1] + lines[2:]) + "\n")
    assert verify(p)[0] is False


def test_a_new_log_object_continues_the_chain(tmp_path):
    make(tmp_path)
    AuditLog(tmp_path / "audit.jsonl").append({"event": "later"})
    assert verify(tmp_path / "audit.jsonl") == (True, 5)
