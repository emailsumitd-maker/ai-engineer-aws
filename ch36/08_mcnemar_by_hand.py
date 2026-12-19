"""McNemar's exact test, worked by hand on a small table, then on the real 37 disagreements."""
from math import comb

from aie.evalstats import mcnemar_exact


# [snip:hand]
def tail_by_hand(only_a: int, only_b: int) -> None:
    n = only_a + only_b                       # the cases where the systems disagree
    low = min(only_a, only_b)
    ways = [comb(n, i) for i in range(low + 1)]
    one_sided = sum(ways) / 2 ** n
    print(f"A wins {only_a}, B wins {only_b}: {n} disagreements, {2**n} equally likely outcomes")
    shown = ways if len(ways) <= 6 else [*ways[:3], "...", ways[-1]]
    print(f"  ways to get {low} or fewer for one side: {shown} add up to {sum(ways)}")
    print(f"  one side {sum(ways)}/{2**n} = {one_sided:.4f}; both sides p = {2 * one_sided:.4f}")
    assert abs(min(1, 2 * one_sided) - mcnemar_exact(only_a, only_b)) < 1e-12
# [/snip]


tail_by_hand(1, 5)          # small enough to check on paper
print()
tail_by_hand(11, 26)        # the v2 against v3 comparison
