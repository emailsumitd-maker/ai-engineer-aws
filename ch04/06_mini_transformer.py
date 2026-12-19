"""A transformer's forward pass in 60 lines of numpy, and the arithmetic of its costs. Offline."""
import numpy as np

from aie import minilm

# [snip:run]
params = minilm.init(vocab=50, d_model=16, n_heads=4, d_ff=64, n_layers=2)
tokens = np.array([3, 7, 7, 1, 9])                       # five token ids
logits, weights = minilm.forward(tokens, params)
print("tokens in      :", tokens.shape)
print("logits out     :", logits.shape, "(a score for each of 50 tokens, at each position)")
print("attention      :", weights[0].shape, "(heads, tokens, tokens), per layer")
print("last-row weights of head 0, layer 0:", np.round(weights[0][0][-1], 2))
print("parameters     :", f"{minilm.count_params(params):,}")
# [/snip]

# [snip:cost]
print("\n--- the same arithmetic for an example 7B-class configuration ---")
layers, d_model, vocab = 32, 4096, 128_000
print(f"parameters ~ {minilm.params_estimate(layers, d_model, vocab) / 1e9:.1f} billion")
per_token = minilm.kv_cache_bytes(layers=32, kv_heads=8, head_dim=128, tokens=1)
print(f"cache per token : {per_token / 1024:.0f} KiB")
for n in (1_000, 100_000):
    print(f"cache at {n:>7,} tokens: {per_token * n / 1e9:6.2f} GB")
# [/snip]
