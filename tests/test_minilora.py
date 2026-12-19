import numpy as np

from aie.minilora import lora_params, make_task, merged, train_lora


def test_an_adapter_starts_exactly_at_the_base_model():
    W0, X, Y, _ = make_task()
    A, B, scale, history = train_lora(W0, X, Y, rank=2, steps=1)
    assert history[0] == float(((X @ W0.T - Y) ** 2).mean())      # B = 0 before the first update


def test_rank_two_learns_a_rank_two_change_and_rank_one_cannot():
    W0, X, Y, _ = make_task(true_rank=2)
    start = float(((X @ W0.T - Y) ** 2).mean())
    loss1 = train_lora(W0, X, Y, rank=1)[3][-1]
    loss2 = train_lora(W0, X, Y, rank=2)[3][-1]
    assert loss2 < 1e-6 and 0.1 * start < loss1 < 0.6 * start


def test_the_frozen_weights_are_never_changed():
    W0, X, Y, _ = make_task()
    before = W0.copy()
    train_lora(W0, X, Y, rank=2, steps=50)
    assert np.array_equal(W0, before)


def test_merging_gives_the_same_outputs_and_one_matrix():
    W0, X, Y, _ = make_task()
    A, B, scale, _ = train_lora(W0, X, Y, rank=2, steps=200)
    assert np.allclose(X @ merged(W0, A, B, scale).T, X @ (W0 + scale * B @ A).T)
    assert merged(W0, A, B, scale).shape == W0.shape


def test_parameter_counts():
    assert lora_params(32, 32, 2) == 128
    assert lora_params(4096, 4096, 16) == 131072
