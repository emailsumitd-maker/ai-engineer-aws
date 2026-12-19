"""Scaled dot-product attention on five tokens. The numbers are hand-set to show the mechanism."""
import numpy as np

tokens = ["the", "attacker", "exploited", "the", "server"]
# dimensions: [is-a-thing, is-a-verb, subject-ish, object-ish]
keys = np.array([[0.1, 0, 0, 0], [1, 0, 1, 0], [0, 1, 0, 0], [0.1, 0, 0, 0], [1, 0, 0, 1]], float)
values = np.eye(5)  # each token hands over a label so we can see what was blended in
# what the verb "exploited" looks for: a subject and an object
query = np.array([0.2, 0, 2.0, 2.0])


def softmax(x):
    e = np.exp(x - x.max())
    return e / e.sum()


# [snip:attn]
scores = keys @ query / np.sqrt(len(query))
weights = softmax(scores)
print("attention paid by 'exploited':")
for t, w in zip(tokens, weights):
    print(f"  {t:<10} {w:5.1%}  {'#' * int(w * 40)}")
mix = weights @ values
# [/snip]
print("blend of values (index = token):", np.round(mix, 2))
