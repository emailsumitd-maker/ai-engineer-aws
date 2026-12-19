import gzip
import json

from aie.dataschema import check_epss, check_kev


def test_kev_checks(tmp_path):
    good = tmp_path / "g.json"
    good.write_text(json.dumps({"vulnerabilities": [{"cveID": "CVE-2099-0001", "dateAdded": "x"}]}))
    assert check_kev(good) == []
    bad = tmp_path / "b.json"
    bad.write_text(json.dumps({"items": []}))
    assert "layout" in check_kev(bad)[0]
    html = tmp_path / "h.json"
    html.write_text("<html>")
    assert "cannot read" in check_kev(html)[0]


def test_epss_checks(tmp_path):
    ok = tmp_path / "ok.csv.gz"
    with gzip.open(ok, "wt") as fh:
        fh.write("#v\ncve,epss,percentile\nCVE-2099-0001,0.5,0.9\n")
    assert check_epss(ok) == []
    pct = tmp_path / "p.csv"
    pct.write_text("cve,epss,percentile\nCVE-2099-0001,50.0,90.0\n")
    assert "between 0 and 1" in check_epss(pct)[0]
    cols = tmp_path / "c.csv"
    cols.write_text("id,score\nA,0.1\n")
    assert "missing columns" in check_epss(cols)[0]
