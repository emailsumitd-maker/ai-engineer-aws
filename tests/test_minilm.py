import numpy as np

from aie import minilm as m


def test_shapes_and_probabilities():
    params = m.init(vocab=50, d_model=16, n_heads=4, n_layers=2)
    logits, weights = m.forward(np.array([3, 7, 7, 1, 9]), params)
    assert logits.shape == (5, 50)
    assert len(weights) == 2 and weights[0].shape == (4, 5, 5)
    assert np.allclose(weights[0].sum(-1), 1.0)


def test_attention_never_looks_ahead():
    params = m.init(seed=1)
    _, w = m.forward(np.array([1, 2, 3, 4]), params)
    assert np.allclose(np.triu(w[0][0], k=1), 0.0, atol=1e-9)


def test_changing_a_later_token_does_not_change_earlier_outputs():
    params = m.init(seed=2)
    a, _ = m.forward(np.array([5, 6, 7, 8]), params)
    b, _ = m.forward(np.array([5, 6, 7, 9]), params)
    assert np.allclose(a[:3], b[:3])
    assert not np.allclose(a[3], b[3])


def test_same_input_same_output():
    params = m.init(seed=3)
    x = np.array([4, 4, 2])
    assert np.allclose(m.forward(x, params)[0], m.forward(x, params)[0])


def test_parameter_count_matches_formula_for_tiny_model():
    p = m.init(vocab=50, d_model=16, n_heads=4, d_ff=64, n_layers=2, max_len=32)
    per_layer = 4 * 16 * 16 + 2 * 16 * 64
    assert m.count_params(p) == 50 * 16 + 32 * 16 + 2 * per_layer


def test_kv_cache_example():
    per_token = m.kv_cache_bytes(32, 8, 128, 1)
    assert per_token == 131072
    assert m.kv_cache_bytes(32, 8, 128, 100_000) == 13_107_200_000


def test_rule_of_thumb_for_a_seven_billion_class_model():
    est = m.params_estimate(32, 4096, 128_000)
    assert 6.5e9 < est < 7.5e9
