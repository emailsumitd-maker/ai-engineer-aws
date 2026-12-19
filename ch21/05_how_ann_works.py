"""Approximate nearest-neighbour search from scratch: speed for a little recall. Offline."""
import numpy as np

from aie import miniann as m

# [snip:setup]
X = m.make_data(n=4000, dims=32, clusters=40)       # 4,000 random unit vectors, 40 clumps
rng = np.random.default_rng(1)
noise = 0.15 * rng.normal(size=(100, 32)).astype(np.float32)
Q = X[rng.choice(len(X), 100, replace=False)] + noise
Q /= np.linalg.norm(Q, axis=1, keepdims=True)         # 100 questions near real points
truth = [m.exact_top_k(X, q, 5) for q in Q]           # exact: 4,000 comparisons each
# [/snip]

# [snip:ivf]
ivf = m.IVF(X, n_clusters=40)
print("IVF: clusters opened -> recall@5, comparisons (exact = 4,000)")
for nprobe in (1, 2, 5, 10):
    runs = [ivf.search(q, 5, nprobe) for q in Q]
    recall = np.mean([m.recall_at_k(f, t) for (f, _), t in zip(runs, truth)])
    work = np.mean([c for _, c in runs])
    print(f"  nprobe={nprobe:>2}  recall {recall:.2f}  comparisons {work:6.0f}")
# [/snip]

# [snip:graph]
print("\nGraph walk: random long links per point -> recall@5, comparisons")
for links in (0, 2):
    graph = m.build_graph(X, m=8, long_links=links)
    runs = [m.graph_search(X, graph, q, 5, start=0, beam=64) for q in Q]
    recall = np.mean([m.recall_at_k(f, t) for (f, _), t in zip(runs, truth)])
    work = np.mean([c for _, c in runs])
    print(f"  long links={links}  recall {recall:.2f}  comparisons {work:5.0f}")
# [/snip]

# [snip:quant]
q8, scale = m.quantise_int8(X)
found = [np.argsort(-((q8.astype(np.float32) * scale) @ q))[:5] for q in Q]
recall = np.mean([m.recall_at_k(f, t) for f, t in zip(found, truth)])
print(f"\nint8: {X.nbytes:,} -> {q8.nbytes:,} bytes, recall@5 {recall:.2f}")
# [/snip]
