import json

import pytest

from aie import config
from aie.data import load_cve_record
from aie.evalfiles import load_eval_cases
from aie.sftdata import (check_record, estimate_tokens, from_cve_record, overlap_report,
                         parse_vector, split_by_id, to_record, training_tokens)
from aie.triage_gen import make_cases


def test_a_record_has_system_user_assistant_and_valid_json_answer():
    r = to_record("text", "network", "no", ["other"])
    assert [m["role"] for m in r["messages"]] == ["system", "user", "assistant"]
    assert json.loads(r["messages"][2]["content"]) == {
        "attack_vector": "network", "needs_login": "no", "impact": ["other"]}
    assert check_record(r) == []


@pytest.mark.parametrize("mutate, expect", [
    (lambda r: r["messages"].reverse(), "must come first"),
    (lambda r: r["messages"][-1].update(content="not json"), "not valid JSON"),
    (lambda r: r["messages"][-1].update(content='{"attack_vector":"sky","needs_login":"no"}'),
     "attack_vector"),
    (lambda r: r["messages"][-1].update(content='{"attack_vector":"local","needs_login":"maybe"}'),
     "needs_login"),
    (lambda r: r.update(messages=[]), "at least"),
])
def test_format_mistakes_are_named(mutate, expect):
    r = to_record("t", "local", "yes")
    mutate(r)
    assert any(expect in p for p in check_record(r))


def test_cvss_vectors_are_read_and_odd_ones_refused():
    assert parse_vector("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H") == ("network", "no")
    assert parse_vector("CVSS:3.1/AV:L/AC:L/PR:H/UI:N/S:U/C:H/I:H/A:H") == ("local", "yes")
    assert parse_vector("AV:Q/PR:N") is None and parse_vector(None) is None


def test_a_cve_record_becomes_a_training_record():
    rec = load_cve_record(config.DATA_DIR / "sample" / "cve" / "CVE-2099-0001.json")
    r = from_cve_record(rec)
    assert json.loads(r["messages"][2]["content"])["attack_vector"] == "network"
    assert from_cve_record({"description": "x", "cvss": None}) is None


def test_the_split_is_stable_disjoint_and_near_the_ratio():
    ids = [f"id{i}" for i in range(1000)]
    t1, v1 = split_by_id(ids, 0.1)
    t2, v2 = split_by_id(ids, 0.1)
    assert (t1, v1) == (t2, v2) and not set(t1) & set(v1) and len(t1) + len(v1) == 1000
    assert 70 < len(v1) < 130


def test_overlap_report_counts_near_copies_only():
    train = ["a remote attacker can send a crafted request to the mail relay"]
    test = ["a remote attacker can send a crafted request to the mail relay now",
            "completely different words appear here instead"]
    rep = overlap_report(train, test, 0.8)
    assert rep["with_near_copy"] == 1 and rep["share"] == 0.5


def test_token_estimate_scales_with_words_and_epochs():
    assert estimate_tokens("one two three four") == 5
    recs = [to_record("a b c d", "local", "no")]
    assert training_tokens(recs, 3) == 3 * training_tokens(recs, 1)


def test_the_generator_reproduces_the_committed_evaluation_cases_exactly():
    assert make_cases(240, seed=28, first_id=2000) == load_eval_cases()


def test_other_seeds_give_other_cases():
    a, b = make_cases(50, 40, 5000), make_cases(50, 41, 5000)
    assert [c["text"] for c in a] != [c["text"] for c in b]
