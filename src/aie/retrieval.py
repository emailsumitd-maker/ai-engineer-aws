"""A small retrieval engine: vector index with metadata filters, rank fusion, and metrics.

The embedder is anything with embed_documents(list) and embed_query(str) -- the same two
methods LangChain embedding classes have -- so BedrockEmbeddings drops in unchanged.
"""
import numpy as np

from .lexical import BM25


def matches(metadata: dict, flt: dict) -> bool:
    """True if every filter key equals the metadata value (or is in the given list)."""
    for key, want in (flt or {}).items():
        have = metadata.get(key)
        if isinstance(want, (list, tuple, set)):
            if have not in want:
                return False
        elif have != want:
            return False
    return True


class VectorIndex:
    """Exact (brute force) cosine search. Fine to ~100,000 chunks; see Chapter 22 beyond that."""

    def __init__(self, embedder):
        self.embedder = embedder
        self.items, self._matrix = [], None

    # [snip:vecindex]
    def add(self, chunks: list) -> None:
        vecs = np.array(self.embedder.embed_documents([c.text for c in chunks]), dtype=float)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        vecs = vecs / np.where(norms == 0, 1, norms)
        self.items += list(chunks)
        self._matrix = vecs if self._matrix is None else np.vstack([self._matrix, vecs])

    def search(self, query: str, k: int = 5, flt: dict = None) -> list:
        """Return [(chunk, cosine score)], best first, after applying the metadata filter."""
        if self._matrix is None:
            return []
        q = np.array(self.embedder.embed_query(query), dtype=float)
        n = np.linalg.norm(q)
        scores = self._matrix @ (q / n if n else q)
        order = np.argsort(-scores, kind="stable")
        hits = [(self.items[i], float(scores[i])) for i in order
                if matches(self.items[i].metadata, flt)]
        return hits[:k]
    # [/snip]


class KeywordIndex:
    def __init__(self, chunks: list):
        self.items = list(chunks)
        self.bm25 = BM25([c.text for c in chunks])

    def search(self, query: str, k: int = 5, flt: dict = None) -> list:
        scores = self.bm25.scores(query)
        order = np.argsort(-scores, kind="stable")
        hits = [(self.items[i], float(scores[i])) for i in order
                if scores[i] > 0 and matches(self.items[i].metadata, flt)]
        return hits[:k]


# [snip:rrf]
def rrf(rankings: list, k: int = 60) -> list:
    """Reciprocal rank fusion. Each ranking is a list of ids, best first.

    A id scores 1/(k + rank) in every list it appears in; the sums decide the final order.
    It needs no score scaling, which is why it suits mixing BM25 with cosine scores.
    """
    total = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            total[item] = total.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(total, key=lambda i: (-total[i], i))
# [/snip]


# [snip:hybrid]
def hybrid_search(vec: VectorIndex, kw: KeywordIndex, query: str, k: int = 5,
                  flt: dict = None, pool: int = 20) -> list:
    """Fuse keyword and vector rankings. Returns chunks, best first."""
    by_id = {}
    rankings = []
    for index in (kw, vec):
        hits = index.search(query, k=pool, flt=flt)
        rankings.append([c.id for c, _ in hits])
        by_id.update({c.id: c for c, _ in hits})
    return [by_id[i] for i in rrf(rankings)[:k]]
# [/snip]


def doc_ids(chunks: list) -> list:
    """Unique document ids in rank order (a document may have several chunks in the list)."""
    seen = []
    for c in chunks:
        if c.doc_id not in seen:
            seen.append(c.doc_id)
    return seen


# [snip:recall]
def recall_at_k(retrieved: list, relevant: list, k: int) -> float:
    """Share of the relevant documents that appear in the top k."""
    if not relevant:
        return 0.0
    return len(set(retrieved[:k]) & set(relevant)) / len(set(relevant))
# [/snip]


# [snip:rr]
def reciprocal_rank(retrieved: list, relevant: list) -> float:
    """1 / rank of the first relevant document; 0 if none was found."""
    for rank, doc in enumerate(retrieved, start=1):
        if doc in relevant:
            return 1.0 / rank
    return 0.0
# [/snip]
