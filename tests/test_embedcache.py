from aie.embedcache import CachedEmbedder, estimate_tokens
from aie.lexical import HashEmbedder


class Counting(HashEmbedder):
    def __init__(self):
        super().__init__(32)
        self.sent = []

    def embed_documents(self, texts):
        self.sent += list(texts)
        return super().embed_documents(texts)


def test_second_request_is_free(tmp_path):
    inner = Counting()
    emb = CachedEmbedder(inner, "m1", tmp_path / "c.json")
    first = emb.embed_documents(["alpha beta", "gamma"])
    second = emb.embed_documents(["gamma", "alpha beta"])
    assert second == [first[1], first[0]]
    assert inner.sent == ["alpha beta", "gamma"] and emb.calls == 2


def test_duplicates_in_one_call_are_sent_once(tmp_path):
    inner = Counting()
    CachedEmbedder(inner, "m1", tmp_path / "c.json").embed_documents(["x y", "x y", "x y"])
    assert inner.sent == ["x y"]


def test_cache_survives_a_new_object_but_not_a_new_model(tmp_path):
    path = tmp_path / "c.json"
    CachedEmbedder(Counting(), "m1", path).embed_documents(["alpha"])
    again = Counting()
    CachedEmbedder(again, "m1", path).embed_documents(["alpha"])
    assert again.sent == []
    other = Counting()
    CachedEmbedder(other, "m2", path).embed_documents(["alpha"])
    assert other.sent == ["alpha"]


def test_queries_are_cached_separately_from_documents(tmp_path):
    emb = CachedEmbedder(HashEmbedder(32), "m1", tmp_path / "c.json")
    emb.embed_query("alpha")
    emb.embed_query("alpha")
    assert emb.calls == 1


def test_token_estimate():
    assert estimate_tokens(["a" * 4700]) == 1001
