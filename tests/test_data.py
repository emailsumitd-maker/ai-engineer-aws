"""Tests for aie.data, run against the synthetic sample (no network, no AWS)."""
import pytest

from aie import config
from aie.data import (dossier, load_attack, load_cve_record, load_epss,
                      load_kev, load_sigma)

S = config.DATA_DIR / "sample"


# [snip:t_kev]
def test_kev_is_keyed_by_cve():
    kev = load_kev(S / "kev.json")
    assert set(kev) == {"CVE-2099-0001", "CVE-2099-0002"}
    assert kev["CVE-2099-0001"]["knownRansomwareCampaignUse"] == "Known"
# [/snip]


def test_epss_skips_comment_line_and_parses_floats():
    epss = load_epss(S / "epss.csv.gz")
    assert len(epss) == 4
    assert epss["CVE-2099-0001"] == pytest.approx((0.9712, 0.9991))


def test_cve_record_summary():
    r = load_cve_record(S / "cve" / "CVE-2099-0001.json")
    assert r["id"] == "CVE-2099-0001"
    assert r["cwes"] == ["CWE-94"]
    assert r["cvss"]["score"] == 9.8 and r["cvss"]["version"] == "cvssV3_1"
    assert r["products"] == ["ExampleCorp WebGateway"]


def test_attack_ignores_revoked_and_non_techniques():
    ids = {t["id"] for t in load_attack(S / "attack.json")}
    assert ids == {"T1190", "T1059", "T1059.001"}


def test_sigma_links_rule_to_technique():
    rules = load_sigma(S / "sigma")
    assert rules[0]["techniques"] == ["T1059.001"]
    assert rules[0]["author"] == "Course sample"


def test_dossier_distinguishes_absent_from_not_downloaded():
    d = dossier("cve-2099-0002", use="sample")  # in KEV and EPSS, no record file
    assert d["in_kev"] is True and d["epss"] is not None and d["record"] is None
    d = dossier("CVE-2099-0004", use="sample")  # EPSS only
    assert d["in_kev"] is False and d["epss"]["score"] == pytest.approx(0.0004)
