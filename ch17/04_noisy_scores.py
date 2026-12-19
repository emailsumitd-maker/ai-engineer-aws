"""How much does a score move when nothing about the agent changes? Seeded simulation."""
import numpy as np

TRUE_RATE = 0.80          # the agent really is right 80% of the time
rng = np.random.default_rng(17)

print(f"true pass rate {TRUE_RATE:.0%}; each row repeats the whole evaluation 2,000 times")
print(f"{'cases':>6} {'lowest 5%':>10} {'median':>8} {'highest 5%':>11} {'chance of 90%+':>15}")
for n in (8, 20, 40, 100, 400):
    scores = rng.binomial(n, TRUE_RATE, size=2000) / n
    lo, mid, hi = np.percentile(scores, [5, 50, 95])
    print(f"{n:>6} {lo:>10.0%} {mid:>8.0%} {hi:>11.0%} {np.mean(scores >= 0.9):>15.1%}")
