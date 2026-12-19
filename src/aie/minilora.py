"""LoRA in numpy: teach a frozen layer a small change by training two thin matrices.

A layer maps x to W x. Fine-tuning changes W to W + D. Full fine-tuning trains every number in D.
LoRA says: D is probably simple, so write it as B @ A with a small inner size r (the rank), freeze
W, and train only A (r x d_in) and B (d_out x r). B starts at zero, so training starts exactly
from the base model. No framework, no GPU: gradients are written by hand.
"""
import numpy as np


# [snip:task]
def make_task(d_in=32, d_out=32, true_rank=2, n=400, seed=0):
    """A frozen layer W0 and data from a target layer W0 + (a rank-`true_rank` change)."""
    rng = np.random.default_rng(seed)
    W0 = rng.normal(0, 0.5, (d_out, d_in))
    D = rng.normal(0, 0.5, (d_out, true_rank)) @ rng.normal(0, 0.5, (true_rank, d_in))
    X = rng.normal(0, 1, (n, d_in))
    return W0, X, X @ (W0 + D).T, D
# [/snip]


# [snip:train]
def train_lora(W0, X, Y, rank, alpha=None, steps=3000, lr=0.01, seed=1):
    """Train A and B by Adam; W0 never changes. Returns (A, B, scale, loss history)."""
    rng = np.random.default_rng(seed)
    d_out, d_in = W0.shape
    scale = (alpha or rank) / rank
    A = rng.normal(0, 0.1, (rank, d_in))
    B = np.zeros((d_out, rank))                          # zero: start exactly at the base model
    m = [np.zeros_like(A), np.zeros_like(B)]
    v = [np.zeros_like(A), np.zeros_like(B)]
    history = []
    for t in range(1, steps + 1):
        err = X @ (W0 + scale * B @ A).T - Y             # (n, d_out)
        history.append(float((err ** 2).mean()))
        dW = (2 / err.size) * err.T @ X                  # gradient on the effective weight
        grads = [scale * B.T @ dW, scale * dW @ A.T]     # dA, dB
        for i, (p, g) in enumerate(zip((A, B), grads)):
            m[i] = 0.9 * m[i] + 0.1 * g
            v[i] = 0.999 * v[i] + 0.001 * g * g
            p -= lr * (m[i] / (1 - 0.9 ** t)) / (np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
    return A, B, scale, history
# [/snip]


def lora_params(d_in: int, d_out: int, rank: int) -> int:
    return rank * (d_in + d_out)


def merged(W0, A, B, scale):
    """Fold the adapter into the weights: one matrix again, no extra cost at inference."""
    return W0 + scale * B @ A
