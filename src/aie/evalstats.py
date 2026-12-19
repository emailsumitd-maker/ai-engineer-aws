"""Statistics for comparing and trusting evaluations. Plain Python, no model, no numpy.

Questions answered here
  mcnemar_exact       are two systems really different on the SAME cases?
  paired_bootstrap    how big is the difference, with a margin of error?
  cohen_kappa         do two raters (a person and an LLM judge) agree beyond luck?
  position_consistency  does a judge change its mind when the answers swap places?
  pass_at_k / pass_pow_k   what do repeated tries say (can it succeed vs always succeeds)?
  cases_needed        how many cases are enough to see a difference of a given size?
  gate                a yes/no for a release, with reasons
"""
import math
import random
from statistics import NormalDist


def paired_counts(a: list, b: list) -> tuple:
    """(both right, only A right, only B right, both wrong) for two lists of True/False."""
    if len(a) != len(b):
        raise ValueError("both systems must be scored on the same cases")
    both = sum(x and y for x, y in zip(a, b))
    only_a = sum(x and not y for x, y in zip(a, b))
    only_b = sum(y and not x for x, y in zip(a, b))
    return both, only_a, only_b, len(a) - both - only_a - only_b


# [snip:mcnemar]
def mcnemar_exact(only_a: int, only_b: int) -> float:
    """Two-sided exact p-value. Only the cases where the systems DISAGREE carry information.
    If there is no real difference, each disagreement is a fair coin flip."""
    n = only_a + only_b
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(only_a, only_b) + 1)) / 2 ** n
    return min(1.0, 2 * tail)
# [/snip]


# [snip:bootstrap]
def paired_bootstrap(a: list, b: list, rounds: int = 10_000, seed: int = 7) -> tuple:
    """(difference B minus A, low, high): a 95% interval from resampling whole cases."""
    rng = random.Random(seed)
    n = len(a)
    diffs = []
    for _ in range(rounds):
        picks = [rng.randrange(n) for _ in range(n)]
        diffs.append(sum(b[i] - a[i] for i in picks) / n)
    diffs.sort()
    return (sum(b) - sum(a)) / n, diffs[int(0.025 * rounds)], diffs[int(0.975 * rounds) - 1]
# [/snip]


# [snip:kappa]
def cohen_kappa(a: list, b: list) -> float:
    """Agreement of two raters beyond chance: 1 perfect, 0 no better than luck, <0 worse."""
    if len(a) != len(b) or not a:
        raise ValueError("need two equal, non-empty lists")
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    labels = set(a) | set(b)
    chance = sum((a.count(k) / n) * (b.count(k) / n) for k in labels)
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)
# [/snip]


def position_consistency(verdicts: list) -> float:
    """Each item is (winner when A is shown first, winner when B is shown first), both given as
    'A' or 'B' in terms of the REAL systems. A fair judge picks the same winner both times."""
    return sum(first == second for first, second in verdicts) / len(verdicts)


# [snip:passk]
def pass_at_k(n: int, c: int, k: int) -> float:
    """Chance that at least one of k tries succeeds, estimated from n tries with c successes."""
    if k > n:
        raise ValueError("k cannot exceed n")
    if n - c < k:
        return 1.0
    return 1 - math.comb(n - c, k) / math.comb(n, k)


def pass_pow_k(n: int, c: int, k: int) -> float:
    """Chance that ALL k tries succeed (the reliability a user feels), from n tries, c right."""
    if k > n:
        raise ValueError("k cannot exceed n")
    return math.comb(c, k) / math.comb(n, k)
# [/snip]


def cases_needed(only_a: float, only_b: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Cases needed to detect a real difference (normal approximation for McNemar's test).
    only_a / only_b are the SHARES of cases where just A / just B is right."""
    z = NormalDist().inv_cdf
    disagree, gap = only_a + only_b, abs(only_b - only_a)
    if gap == 0:
        raise ValueError("no difference to detect")
    top = z(1 - alpha / 2) * math.sqrt(disagree) + z(power) * math.sqrt(disagree - gap ** 2)
    return math.ceil(top ** 2 / gap ** 2)


# [snip:gate]
def gate(baseline: list, candidate: list, max_drop: float = 0.03, alpha: float = 0.05) -> dict:
    """Release check. FAIL if the candidate is clearly worse, or worse by more than max_drop."""
    both, only_base, only_cand, neither = paired_counts(baseline, candidate)
    n = len(baseline)
    drop = (sum(baseline) - sum(candidate)) / n
    p = mcnemar_exact(only_base, only_cand)
    reasons = []
    if drop > max_drop:
        reasons.append(f"accuracy fell by {drop:.1%} (allowed {max_drop:.1%})")
    if only_base > only_cand and p < alpha:
        reasons.append(f"significantly worse (exact p = {p:.3f})")
    return {"passed": not reasons, "reasons": reasons, "drop": drop, "p": p,
            "only_baseline": only_base, "only_candidate": only_cand}
# [/snip]
