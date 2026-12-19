"""How many cases do I need to see a difference? Arithmetic only.

'only B right' and 'only A right' are the SHARES of cases where just one system is right.
The fewer cases on which the systems disagree, the more cases you need.
"""
from aie.evalstats import cases_needed

# [snip:table]
print("A wins on 5% of cases; B wins on the share shown. Cases needed (95% sure, 80% power):\n")
print(f"{'B wins on':>10} {'B better by':>12} {'cases':>8}")
for b_only in (0.08, 0.10, 0.15, 0.20, 0.30):
    print(f"{b_only:>10.0%} {b_only - 0.05:>12.0%} {cases_needed(0.05, b_only):>8}")
# [/snip]
# [snip:gap]
print("\nThe same 3-point gap needs very different numbers of cases:")
for a_only, b_only in ((0.02, 0.05), (0.10, 0.13), (0.20, 0.23)):
    print(f"  A wins {a_only:.0%}, B wins {b_only:.0%}: {cases_needed(a_only, b_only)} cases")
# [/snip]
