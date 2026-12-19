import pytest

from aie.tickets import open_ticket


def test_creates_numbered_tickets(tmp_path):
    p = tmp_path / "t.jsonl"
    assert open_ticket("CVE-2099-0001", "urgent", "patch", p)["ticket"] == "SEC-0001"
    assert open_ticket("CVE-2099-0002", "low", "watch", p)["ticket"] == "SEC-0002"


def test_rejects_bad_input(tmp_path):
    with pytest.raises(ValueError):
        open_ticket("not-a-cve", "urgent", "x", tmp_path / "t.jsonl")
    with pytest.raises(ValueError):
        open_ticket("CVE-2099-0001", "asap", "x", tmp_path / "t.jsonl")
