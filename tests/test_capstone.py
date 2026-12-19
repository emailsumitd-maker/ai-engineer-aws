import sys
from pathlib import Path

import pytest

from aie import capstone
from aie.capstone import Check, _safe, run_acceptance

sys.path.insert(0, str(Path(__file__).parent))
from asgi_client import call, run  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def checks(tmp_path_factory):
    return {
        c.id: c for c in run_acceptance(ROOT, tmp_path_factory.mktemp("acc"), call=call, run=run)
    }


def test_all_but_readiness_pass(checks):
    failed = [(c.id, c.detail) for c in checks.values() if not c.ok and c.id != "A13"]
    assert failed == []


def test_there_are_thirteen_checks_with_unique_ids(checks):
    assert sorted(checks) == [f"A{n:02d}" for n in range(1, 14)]


def test_readiness_only_complains_about_the_blank_runbook(checks):
    assert "Runbook has every section" in checks["A13"].detail
    assert "9 of 10" in checks["A13"].detail


def test_a_crashing_check_is_a_failed_check_not_a_crash():
    def boom():
        raise ValueError("bad")

    result = _safe("X", "0", "demo", boom)
    assert isinstance(result, Check) and not result.ok and "ValueError" in result.detail


def test_without_a_client_the_http_check_is_skipped(tmp_path):
    ids = [c.id for c in run_acceptance(ROOT, tmp_path)]
    assert "A10" not in ids and len(ids) == 12


def test_json_report_roundtrips(checks):
    import json

    data = json.loads(capstone.to_json(list(checks.values())))
    assert len(data["checks"]) == 13 and data["created"].endswith("Z")
