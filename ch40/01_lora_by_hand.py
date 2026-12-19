"""LoRA by hand, in numpy. Runs offline in a second or two.

A frozen layer must learn a hidden change that has rank 2. We try adapters of rank 1, 2 and 4 and
count what each one trains. Then the same arithmetic for the layers of a 7-billion-parameter-class
model, and a check that merging the adapter into the weights changes nothing.
"""
import numpy as np

from aie.minilora import lora_params, make_task, merged, train_lora

W0, X, Y, D = make_task(d_in=32, d_out=32, true_rank=2)
base_loss = float(((X @ W0.T - Y) ** 2).mean())
print(f"layer 32 x 32 = {W0.size} numbers; the hidden change has rank 2")
print(f"loss before training (frozen layer only): {base_loss:.4f}\n")
print(f"{'rank':>4} {'trained numbers':>16} {'share of layer':>15} {'final loss':>12}")
for rank in (1, 2, 4):
    A, B, scale, history = train_lora(W0, X, Y, rank)
    n = lora_params(32, 32, rank)
    print(f"{rank:>4} {n:>16} {n / W0.size:>14.0%} {history[-1]:>12.6f}")

A, B, scale, _ = train_lora(W0, X, Y, 2)
same = np.allclose(X @ merged(W0, A, B, scale).T, X @ (W0 + scale * B @ A).T)
print(f"\nmerging the adapter into the weights gives the same outputs: {same}")

d, layers, mats = 4096, 32, 4
full = layers * mats * d * d
print(f"\nattention matrices of a 4096-wide, 32-layer model: {full:,} numbers")
for rank in (8, 16, 64):
    n = layers * mats * lora_params(d, d, rank)
    print(f"  LoRA rank {rank:>2}: {n:>11,} trained numbers = {n / full:.2%} of them")
