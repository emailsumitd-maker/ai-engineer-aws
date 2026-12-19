"""Can I trust an LLM judge? Two checks. Runs on SIMULATED judgements (no model is called).

The 'human' labels and the 'judge' are random numbers from a seeded generator, built so that
the judge agrees with the human about 85% of the time and, when unsure, prefers whichever
answer comes first. The point is the METHOD: with a real judge you replace the simulated
lists with your own 50-100 human labels and the judge's verdicts on the same items.
"""
import random

from aie.evalstats import cohen_kappa, position_consistency

rng = random.Random(28)
human = [rng.random() < 0.7 for _ in range(100)]                  # 70% of briefs are good
judge = [h if rng.random() < 0.85 else not h for h in human]      # 85% agreement

agree = sum(h == j for h, j in zip(human, judge)) / len(human)
print(f"raw agreement {agree:.0%}, Cohen's kappa {cohen_kappa(human, judge):.2f}")
always_yes = [True] * 100
print(f"a lazy judge that says 'good' every time: agreement "
      f"{sum(h for h in human) / 100:.0%}, kappa {cohen_kappa(human, always_yes):.2f}\n")

# Pairwise judging: which of two answers is better? Ask twice, swapping the order.
pairs = []
for _ in range(100):
    truly_better = rng.choice("AB")
    sure = rng.random() < 0.7
    # when unsure, the judge picks whichever answer is shown FIRST; in the swapped
    # order the real B is shown first, so an unsure judge now says "B"
    first = truly_better if sure else "A"
    second = truly_better if sure else "B"
    pairs.append((first, second))
print(f"same verdict when the answers swap places: {position_consistency(pairs):.0%}")
print("A fair judge scores 100% here. Anything lower is position bias: report only verdicts that")
print("are stable under the swap, and count the rest as ties.")
