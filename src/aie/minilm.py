"""A tiny transformer forward pass in numpy, to see the mechanism and count its costs.

The weights are random, so the output is meaningless. What matters is the shape of every step,
the causal mask, and the arithmetic of parameters and memory. No model, no network.
"""
import numpy as np


def softmax(x, axis=-1):
    e = np.exp(x - x.max(axis=axis, keepdims=True))
    return e / e.sum(axis=axis, keepdims=True)


def layer_norm(x, eps=1e-5):
    return (x - x.mean(-1, keepdims=True)) / np.sqrt(x.var(-1, keepdims=True) + eps)


def gelu(x):
    return 0.5 * x * (1 + np.tanh(np.sqrt(2 / np.pi) * (x + 0.044715 * x ** 3)))


def init(vocab=50, d_model=16, n_heads=4, d_ff=64, n_layers=2, max_len=32, seed=0):
    rng = np.random.default_rng(seed)
    w = lambda *shape: rng.normal(0, 0.1, shape)  # noqa: E731
    layers = [{"Wq": w(d_model, d_model), "Wk": w(d_model, d_model), "Wv": w(d_model, d_model),
               "Wo": w(d_model, d_model), "W1": w(d_model, d_ff), "W2": w(d_ff, d_model)}
              for _ in range(n_layers)]
    return {"embed": w(vocab, d_model), "pos": w(max_len, d_model), "layers": layers,
            "n_heads": n_heads}


# [snip:attn]
def attention(x, p, n_heads):
    """Causal multi-head self-attention. x is (tokens, d_model). Returns output and weights."""
    n, d = x.shape
    hd = d // n_heads
    split = lambda m: (x @ m).reshape(n, n_heads, hd).transpose(1, 0, 2)  # noqa: E731
    q, k, v = split(p["Wq"]), split(p["Wk"]), split(p["Wv"])      # (heads, tokens, head_dim)
    scores = q @ k.transpose(0, 2, 1) / np.sqrt(hd)                # (heads, tokens, tokens)
    scores = np.where(np.tril(np.ones((n, n), bool)), scores, -1e9)  # no peeking ahead
    weights = softmax(scores)
    out = (weights @ v).transpose(1, 0, 2).reshape(n, d)           # glue the heads together
    return out @ p["Wo"], weights
# [/snip]


# [snip:block]
def block(x, p, n_heads):
    """One transformer block: attention then a small network, each added back (residual)."""
    a, weights = attention(layer_norm(x), p, n_heads)
    x = x + a                           # residual: keep what we had, add what we learned
    x = x + gelu(layer_norm(x) @ p["W1"]) @ p["W2"]   # feed-forward network, per token
    return x, weights
# [/snip]


# [snip:forward]
def forward(tokens, params):
    """Token ids in, a score for every possible next token out (for each position)."""
    x = params["embed"][tokens] + params["pos"][: len(tokens)]     # look up vectors, add position
    all_weights = []
    for p in params["layers"]:
        x, w = block(x, p, params["n_heads"])
        all_weights.append(w)
    logits = layer_norm(x) @ params["embed"].T      # compare with every token vector
    return logits, all_weights
# [/snip]


def count_params(params):
    n = params["embed"].size + params["pos"].size
    return n + sum(m.size for layer in params["layers"] for m in layer.values())


def params_estimate(layers, d_model, vocab):
    """Rule of thumb: about 12 * layers * d_model^2 for the blocks, plus the embedding table."""
    return 12 * layers * d_model ** 2 + vocab * d_model


def kv_cache_bytes(layers, kv_heads, head_dim, tokens, bytes_per_number=2):
    """Memory the model keeps per conversation so it need not re-read old tokens each step."""
    return 2 * layers * kv_heads * head_dim * bytes_per_number * tokens
