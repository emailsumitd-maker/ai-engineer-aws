import pytest

from aie.chunking import Chunk
from aie.lexical import BM25, HashEmbedder, tokenize
from aie.retrieval import (KeywordIndex, VectorIndex, doc_ids, hybrid_search, matches,
                           recall_at_k, reciprocal_rank, rrf)


def chunk(i, text, **meta):
    return Chunk(f"{i}#0", i, text, 0, {"doc_id": i, **meta})


CHUNKS = [
    chunk("a", "scheduled task persistence after reboot", platform="windows"),
    chunk("b", "cron entry persistence on linux servers", platform="linux"),
    chunk("c", "password spraying across many accounts", platform="any"),
]


def test_tokenize_drops_stop_words():
    assert tokenize("How do the Attackers persist?") == ["attackers", "persist"]


def test_bm25_prefers_rarer_matching_words():
    s = BM25([c.text for c in CHUNKS]).scores("persistence reboot")
    assert s[0] > s[1] > s[2] == 0


def test_hash_embedder_is_deterministic_and_normalised():
    e = HashEmbedder(64)
    v1, v2 = e.embed_query("scheduled task"), e.embed_query("scheduled task")
    assert v1 == v2 and sum(x * x for x in v1) == pytest.approx(1.0)


def test_trigrams_match_word_forms():
    idx = VectorIndex(HashEmbedder())
    idx.add(CHUNKS)
    assert idx.search("persist", k=1)[0][0].doc_id in ("a", "b")


def test_filter_limits_results():
    idx = VectorIndex(HashEmbedder())
    idx.add(CHUNKS)
    hits = idx.search("persistence", k=5, flt={"platform": "linux"})
    assert [c.doc_id for c, _ in hits] == ["b"]
    assert matches({"x": 1}, {"x": [1, 2]}) and not matches({"x": 3}, {"x": [1, 2]})


def test_rrf_rewards_agreement():
    assert rrf([["a", "b", "c"], ["c", "a", "b"]])[0] == "a"
    assert rrf([["x"], ["y"]]) == ["x", "y"]        # ties break alphabetically


def test_hybrid_returns_chunks_from_both_rankings():
    vec = VectorIndex(HashEmbedder())
    vec.add(CHUNKS)
    out = hybrid_search(vec, KeywordIndex(CHUNKS), "persistence reboot", k=2)
    assert out[0].doc_id == "a"


def test_metrics():
    assert recall_at_k(["x", "a", "b"], ["a", "b", "c"], 2) == pytest.approx(1 / 3)
    assert reciprocal_rank(["x", "a"], ["a"]) == 0.5
    assert reciprocal_rank(["x"], ["a"]) == 0.0
    assert doc_ids([chunk("a", "t"), chunk("a", "u"), chunk("b", "v")]) == ["a", "b"]


def test_bm25_rare_term_outweighs_common_term():
    from aie.lexical import BM25
    bm = BM25(["clear the event logs to hide activity", "forward event logs to a central store",
               "a scheduled task gives persistence after a reboot"])
    s = bm.scores("clear logs")
    assert s[0] > s[1] > s[2] == 0
    only_logs = bm.scores("logs")
    assert only_logs[0] == only_logs[1]
