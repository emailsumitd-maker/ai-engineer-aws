"""Tests for the policy and the decision checker, on the synthetic sample data."""
from aie.data import dossier
from aie.decision import Reason, TriageDecision, check_decision, policy_priority


def make(cve, priority, source="sample"):
    return TriageDecision(
        cve_id=cve, priority=priority, summary="x", data_source=source,
        reasons=[Reason(fact="f", source="kev_lookup")],
    )


def test_policy_on_sample_data():
    assert policy_priority(dossier("CVE-2099-0001", "sample"))[0] == "urgent"   # in KEV
    assert policy_priority(dossier("CVE-2099-0002", "sample"))[0] == "urgent"   # in KEV
    assert policy_priority(dossier("CVE-2099-0003", "sample"))[0] == "low"      # EPSS 0.031
    assert policy_priority(dossier("CVE-2099-0004", "sample"))[0] == "low"      # EPSS 0.0004


def test_policy_branches_without_a_dossier():
    assert policy_priority({"in_kev": False, "epss": {"score": 0.7}})[0] == "high"
    assert policy_priority({"in_kev": False, "epss": {"score": 0.2},
                            "record": {"cvss": {"score": 9.8}}})[0] == "high"
    assert policy_priority({"in_kev": False, "epss": {"score": 0.2}})[0] == "normal"
    assert policy_priority({"in_kev": False, "epss": None})[0] == "normal"


def test_checker_accepts_a_correct_decision():
    d = dossier("CVE-2099-0001", "sample")
    assert check_decision(make("CVE-2099-0001", "urgent"), d) == []


def test_checker_catches_wrong_priority_wrong_cve_and_wrong_source():
    d = dossier("CVE-2099-0001", "sample")
    problems = check_decision(make("CVE-2099-0002", "low", source="raw"), d)
    assert len(problems) == 3
    assert any("policy says 'urgent'" in p for p in problems)
