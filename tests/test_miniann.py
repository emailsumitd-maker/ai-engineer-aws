import numpy as np

from aie import miniann as m


def setup():
    X = m.make_data(n=1500, dims=24, clusters=20, seed=3)
    rng = np.random.default_rng(4)
    Q = X[rng.choice(len(X), 40, replace=False)] + 0.15 * rng.normal(size=(40, 24)).astype(np.float32)
    Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    return X, Q, [m.exact_top_k(X, q, 5) for q in Q]


def test_ivf_with_all_clusters_equals_exact():
    X, Q, truth = setup()
    ivf = m.IVF(X, n_clusters=20)
    for q, t in zip(Q, truth):
        found, _ = ivf.search(q, 5, nprobe=20)
        assert m.recall_at_k(found, t) == 1.0


def test_ivf_trades_recall_for_work():
    X, Q, truth = setup()
    ivf = m.IVF(X, n_clusters=20)
    runs = [ivf.search(q, 5, nprobe=2) for q in Q]
    assert np.mean([c for _, c in runs]) < 0.4 * len(X)
    assert np.mean([m.recall_at_k(f, t) for (f, _), t in zip(runs, truth)]) > 0.8


def test_more_probes_never_hurt_on_average():
    X, Q, truth = setup()
    ivf = m.IVF(X, n_clusters=20)
    avg = lambda n: np.mean([m.recall_at_k(ivf.search(q, 5, n)[0], t) for q, t in zip(Q, truth)])  # noqa: E731
    assert avg(1) <= avg(3) <= avg(8) + 1e-9


def test_graph_without_long_links_is_stuck_in_an_island():
    X, Q, truth = setup()
    g = m.build_graph(X, m=6, long_links=0)
    r = np.mean([m.recall_at_k(m.graph_search(X, g, q, 5, 0, 32)[0], t) for q, t in zip(Q, truth)])
    assert r < 0.3


def test_graph_with_long_links_finds_most_for_less_work():
    X, Q, truth = setup()
    g = m.build_graph(X, m=6, long_links=3)
    runs = [m.graph_search(X, g, q, 5, 0, 64) for q in Q]
    assert np.mean([m.recall_at_k(f, t) for (f, _), t in zip(runs, truth)]) > 0.7
    assert np.mean([c for _, c in runs]) < 0.5 * len(X)


def test_quantisation_sizes():
    X, _, _ = setup()
    q8, scale = m.quantise_int8(X)
    assert q8.nbytes * 4 == X.nbytes
    assert m.binarise(X).nbytes * 32 == X.nbytes if X.shape[1] % 8 == 0 else True
    assert np.abs(q8.astype(np.float32) * scale - X).max() < scale
