import gzip
import json
from datetime import date, datetime, timezone

import pytest

from aie import ingest as ig
from aie import ingest_lambda as il

DAY = date(2099, 1, 5)
NOW = datetime(2099, 1, 5, 5, 17, tzinfo=timezone.utc)
KEV = json.dumps({"vulnerabilities": [{"cveID": "CVE-2099-0001"}]}).encode()
EPSS = gzip.compress(b"#model_version:v2099\ncve,epss,percentile\nCVE-2099-0001,0.5,0.9\n")
ATTACK = json.dumps({"objects": [{"type": "attack-pattern"}]}).encode()
BODIES = {"kev": KEV, "epss": EPSS, "attack": ATTACK}


def fetch_for(overrides=None):
    """A fake network: the answer depends on which feed the URL belongs to, not on the day."""
    bodies = dict(BODIES, **(overrides or {}))

    def fetch(url):
        feed = next(f for f in ig.FEEDS if url.startswith(f.url.split("{")[0]))
        body = bodies[feed.name]
        if isinstance(body, Exception):
            raise body
        return body
    return fetch


def statuses(report):
    return {r["feed"]: r["status"] for r in report}


def test_first_run_stores_all_with_partitioned_keys(tmp_path):
    store = ig.DirStore(tmp_path)
    report = ig.ingest(ig.FEEDS, fetch_for(), store, DAY, NOW)
    assert set(statuses(report).values()) == {"stored"}
    assert (tmp_path / "raw/kev/dt=2099-01-05/kev.json").read_bytes() == KEV
    meta = json.loads((tmp_path / "raw/kev/dt=2099-01-05/kev.json.meta.json").read_text())
    assert meta["licence"].startswith("CC0") and meta["sha256"] and meta["bytes"] == len(KEV)


def test_second_run_with_same_content_is_unchanged(tmp_path):
    store = ig.DirStore(tmp_path)
    ig.ingest(ig.FEEDS, fetch_for(), store, DAY, NOW)
    report = ig.ingest(ig.FEEDS, fetch_for(), store, date(2099, 1, 6), NOW)
    assert set(statuses(report).values()) == {"unchanged"}
    assert not (tmp_path / "raw/kev/dt=2099-01-06").exists()


# [snip:changed]
def test_changed_content_is_stored_as_a_new_partition(tmp_path):
    store = ig.DirStore(tmp_path)
    ig.ingest(ig.FEEDS, fetch_for(), store, DAY, NOW)
    new = json.dumps({"vulnerabilities": [{"cveID": "CVE-2099-0002"}]}).encode()
    report = ig.ingest(ig.FEEDS[:1], lambda url: new, store, date(2099, 1, 6), NOW)
    assert statuses(report) == {"kev": "stored"}
    assert (tmp_path / "raw/kev/dt=2099-01-05/kev.json").read_bytes() == KEV     # old kept
    assert (tmp_path / "raw/kev/dt=2099-01-06/kev.json").read_bytes() == new
# [/snip]


# [snip:bad]
def test_invalid_download_never_replaces_good_data(tmp_path):
    store = ig.DirStore(tmp_path)
    ig.ingest(ig.FEEDS, fetch_for(), store, DAY, NOW)
    report = ig.ingest(ig.FEEDS[:1], lambda url: b"<html>Rate limited</html>", store,
                       date(2099, 1, 6), NOW)
    assert statuses(report) == {"kev": "invalid"}
    assert not (tmp_path / "raw/kev/dt=2099-01-06").exists()
# [/snip]


def test_empty_list_is_invalid(tmp_path):
    report = ig.ingest(ig.FEEDS[:1], lambda url: b'{"vulnerabilities": []}',
                       ig.DirStore(tmp_path), DAY, NOW)
    assert statuses(report) == {"kev": "invalid"}


def test_one_failing_feed_does_not_stop_the_others(tmp_path):
    fetch = fetch_for({"kev": ConnectionError("boom")})
    report = ig.ingest(ig.FEEDS, fetch, ig.DirStore(tmp_path), DAY, NOW)
    assert statuses(report) == {"kev": "failed", "epss": "stored", "attack": "stored"}


def test_epss_check_rejects_wrong_file():
    with pytest.raises(ValueError):
        ig._epss_check(gzip.compress(b"hello\nworld\n"))


def test_lambda_run_raises_when_a_feed_failed(tmp_path):
    with pytest.raises(RuntimeError, match="kev"):
        il.run(ig.DirStore(tmp_path), fetch=lambda url: b"nope")


def test_lambda_run_returns_report_on_success(tmp_path):
    out = il.run(ig.DirStore(tmp_path), fetch=fetch_for())
    assert {r["status"] for r in out["report"]} == {"stored"}


class FakeS3:
    def __init__(self):
        self.objects = {}

    def put_object(self, Bucket, Key, Body, Metadata, ServerSideEncryption):
        assert ServerSideEncryption == "AES256"
        self.objects[Key] = (Body, Metadata)

    def get_paginator(self, name):
        outer = self

        class P:
            def paginate(self, Bucket, Prefix):
                yield {"Contents": [{"Key": k} for k in outer.objects if k.startswith(Prefix)]}
        return P()

    def head_object(self, Bucket, Key):
        return {"Metadata": self.objects[Key][1]}


def test_s3_store_follows_the_same_contract():
    s3 = FakeS3()
    store = ig.S3Store(s3, "lake")
    first = ig.ingest(ig.FEEDS, fetch_for(), store, DAY, NOW)
    again = ig.ingest(ig.FEEDS, fetch_for(), store, DAY, NOW)
    assert set(statuses(first).values()) == {"stored"}
    assert set(statuses(again).values()) == {"unchanged"}
    assert "raw/kev/dt=2099-01-05/kev.json" in s3.objects
