"""One try or several? pass@k and pass^k for a case, from n tries with c successes. Runs offline.

pass@k : chance that AT LEAST ONE of k tries works (good for 'can it ever do this?').
pass^k : chance that ALL k tries work (what a user feels if they run it k times).
"""
from aie.evalstats import pass_at_k, pass_pow_k

# [snip:repeats]
n = 10
print(f"{'c of 10 right':>13} {'pass@1':>8} {'pass@3':>8} {'pass^3':>8} {'pass^5':>8}")
for c in (10, 9, 7, 5, 2):
    print(f"{c:>13} {pass_at_k(n, c, 1):>8.2f} {pass_at_k(n, c, 3):>8.2f} "
          f"{pass_pow_k(n, c, 3):>8.2f} {pass_pow_k(n, c, 5):>8.2f}")
# [/snip]
print("\nA case that works 7 times in 10 looks fine on pass@3 (0.99) and poor on pass^3 (0.29).")
