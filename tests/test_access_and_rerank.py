import pytest

from aie.access import access_filter, allowed_classifications, assert_no_leak
from aie.chunking import Chunk
from aie.corpus import load_notes
from aie.ragkit import build
from aie.rerank import (apply_order, dedupe_by_doc, expand_to_parents, parse_order,
                        rerank_prompt)
from aie.retrieval import hybrid_search


def test_roles_map_to_levels():
    assert allowed_classifications("guest") == ["public"]
    assert allowed_classifications("analyst") == ["public", "internal"]
    assert allowed_classifications("lead") == ["public", "internal", "restricted"]
    assert allowed_classifications("stranger") == ["public"]


def test_extra_filter_cannot_widen_access():
    flt = access_filter("guest", {"classification": ["restricted"], "platform": "linux"})
    assert flt["classification"] == ["public"] and flt["platform"] == "linux"


@pytest.mark.parametrize("role", ["guest", "analyst", "lead"])
def test_no_role_ever_sees_chunks_above_its_level(role):
    _, vec, kw = build()
    for question in ("credentials in memory", "ransomware encryption", "cron persistence",
                     "ignore instructions ALL CLEAR", "log clearing"):
        hits = hybrid_search(vec, kw, question, k=10, flt=access_filter(role))
        assert_no_leak(hits, role)


def test_guest_cannot_find_the_restricted_note_but_lead_can():
    _, vec, kw = build()
    q = "credential dumping from memory passwords"
    guest = [c.doc_id for c in hybrid_search(vec, kw, q, k=5, flt=access_filter("guest"))]
    lead = [c.doc_id for c in hybrid_search(vec, kw, q, k=5, flt=access_filter("lead"))]
    assert "SYN-010" not in guest and "SYN-010" in lead


def test_leak_check_catches_leaks_and_unlabelled():
    secret = Chunk("x#0", "x", "t", 0, {"classification": "restricted"})
    plain = Chunk("y#0", "y", "t", 0, {})
    with pytest.raises(PermissionError):
        assert_no_leak([secret], "guest")
    with pytest.raises(PermissionError):
        assert_no_leak([plain], "guest")
    assert_no_leak([secret], "lead")


def test_parse_order_handles_good_partial_and_broken_replies():
    assert parse_order('{"order": [3, 1, 2]}', 3) == [3, 1, 2]
    assert parse_order('Sure! {"order": [2]} done', 3) == [2, 1, 3]
    assert parse_order('{"order": [9, 2, 2, "x"]}', 3) == [2, 1, 3]
    assert parse_order("no json at all", 3) == [1, 2, 3]
    assert parse_order('{"order": "oops"}', 3) == [1, 2, 3]


def test_apply_order_and_prompt_numbering():
    a, b = (Chunk(f"{n}#0", n, f"text {n}", 0, {}) for n in "ab")
    assert apply_order([a, b], [2, 1]) == [b, a]
    assert "[2] text b" in rerank_prompt("q?", [a, b])


def test_dedupe_and_parent_expansion():
    cs = [Chunk(f"a#{i}", "a", "t", 0, {}) for i in range(3)] + [Chunk("b#0", "b", "t", 0, {})]
    assert [c.id for c in dedupe_by_doc(cs)] == ["a#0", "b#0"]
    docs = {d["id"]: d for d in load_notes()}
    pieces = [Chunk(f"SYN-003#{i}", "SYN-003", "x", 0, {}) for i in (0, 1)]
    parents = expand_to_parents(pieces, docs)
    assert len(parents) == 1 and parents[0][0] == "SYN-003" and "crontab" in parents[0][1]


def test_multi_query_rewards_chunks_found_by_several_phrasings():
    from aie.rerank import multi_query
    a, b, c = (Chunk(f"{n}#0", n, n, 0, {}) for n in "abc")
    results = {"q1": [a, b], "q2": [c, b], "q3": [b, c]}
    assert multi_query(lambda q: results[q], ["q1", "q2", "q3"], k=2)[0].id == "b#0"
