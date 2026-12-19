"""Temperature and top-p on invented logits for the token after 'the flaw is being actively'."""
import numpy as np

tokens = [" exploited", " used", " abused", " discussed", " banana"]
logits = np.array([5.1, 3.9, 3.5, 1.0, -2.0])  # invented numbers, shaped like real ones


# [snip:temp]
def probs(temp):
    z = logits / temp
    e = np.exp(z - z.max())
    return e / e.sum()
# [/snip]


def top_p(p, keep=0.9):
    order = np.argsort(-p)
    cum = np.cumsum(p[order])
    cut = int(np.searchsorted(cum, keep)) + 1
    q = np.zeros_like(p)
    q[order[:cut]] = p[order[:cut]]
    return q / q.sum()


rng = np.random.default_rng(7)
for temp in (0.2, 1.0, 2.0):
    p = probs(temp)
    draws = rng.choice(len(tokens), size=1000, p=p)
    share = np.bincount(draws, minlength=len(tokens)) / 1000
    row = "  ".join(f"{t.strip()} {s:.0%}" for t, s in zip(tokens, share))
    print(f"temperature {temp}: {row}")
p = top_p(probs(1.0), 0.9)
print("temperature 1.0 with top-p 0.9 keeps:", [t.strip() for t, x in zip(tokens, p) if x > 0])
