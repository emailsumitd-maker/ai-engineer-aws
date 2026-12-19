"""How approximate nearest-neighbour search works, in numpy. Three ideas, each ~20 lines.

1. IVF: cluster the vectors; at query time look only inside the closest few clusters.
2. A neighbour graph: walk from a start point to ever-closer points (the idea inside HNSW).
3. Quantisation: store each number in fewer bits.

Data in the demos is random clusters, to show the mechanism. Real text embeddings have
different geometry, so measure recall on YOUR data (Chapter 23).
"""
import numpy as np


def make_data(n=4000, dims=32, clusters=40, spread=0.35, seed=0):
    rng = np.random.default_rng(seed)
    centres = rng.normal(size=(clusters, dims))
    pts = centres[rng.integers(0, clusters, n)] + spread * rng.normal(size=(n, dims))
    return (pts / np.linalg.norm(pts, axis=1, keepdims=True)).astype(np.float32)


def exact_top_k(vectors, q, k):
    """The honest answer: compare with everything. Cost = n distance computations."""
    return np.argsort(-(vectors @ q))[:k]


# [snip:ivf]
class IVF:
    """Inverted-file index: k-means clusters, then search only the nearest `nprobe` of them."""

    def __init__(self, vectors, n_clusters=40, iters=8, seed=0):
        rng = np.random.default_rng(seed)
        self.vectors = vectors
        self.centroids = vectors[rng.choice(len(vectors), n_clusters, replace=False)].copy()
        for _ in range(iters):                                   # a few rounds of k-means
            owner = np.argmax(vectors @ self.centroids.T, axis=1)
            for c in range(n_clusters):
                members = vectors[owner == c]
                if len(members):
                    m = members.mean(axis=0)
                    self.centroids[c] = m / np.linalg.norm(m)
        self.owner = np.argmax(vectors @ self.centroids.T, axis=1)

    def search(self, q, k=5, nprobe=3):
        near = np.argsort(-(self.centroids @ q))[:nprobe]        # which clusters to open
        ids = np.flatnonzero(np.isin(self.owner, near))          # only their members
        top = ids[np.argsort(-(self.vectors[ids] @ q))[:k]]
        return top, len(self.centroids) + len(ids)               # results, distances computed
# [/snip]


# [snip:graph]
def build_graph(vectors, m=8, long_links=0, seed=0):
    """Link each point to its m nearest neighbours, plus a few random long-range links.

    Without the long links, a graph over clustered data splits into islands and a walk that
    starts in one island can never reach another. Real HNSW solves this with layers."""
    sims = vectors @ vectors.T
    np.fill_diagonal(sims, -np.inf)
    near = np.argsort(-sims, axis=1)[:, :m]
    if not long_links:
        return near
    far = np.random.default_rng(seed).integers(0, len(vectors), (len(vectors), long_links))
    return np.hstack([near, far])

# [/snip]


# [snip:gsearch]
def graph_search(vectors, graph, q, k=5, start=0, beam=16):
    """Greedy walk: expand the best unexpanded point on the shortlist until none is left."""
    score = lambda i: float(vectors[i] @ q)  # noqa: E731
    best, expanded, cost = {start: score(start)}, set(), 1
    while True:
        todo = [i for i in sorted(best, key=best.get, reverse=True) if i not in expanded]
        if not todo:
            break
        node = todo[0]
        expanded.add(node)
        for nb in map(int, graph[node]):                  # look at the neighbours' neighbours
            if nb not in best:
                best[nb] = score(nb)
                cost += 1
        best = dict(sorted(best.items(), key=lambda kv: -kv[1])[:beam])  # keep shortlist short
    return np.array(sorted(best, key=best.get, reverse=True)[:k]), cost
# [/snip]


# [snip:quant]
def quantise_int8(vectors):
    """Store each number as one byte instead of four: 4x smaller, tiny loss of accuracy."""
    scale = float(np.abs(vectors).max()) / 127
    return np.round(vectors / scale).astype(np.int8), scale


def binarise(vectors):
    """One bit per number: 32x smaller. Recall must be measured on your own data."""
    return np.packbits(vectors > 0, axis=1)


def recall_at_k(found, truth):
    return len(set(found.tolist()) & set(truth.tolist())) / len(truth)
# [/snip]
