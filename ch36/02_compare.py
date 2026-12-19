"""Is system B really better than system A? Runs offline.

    uv run python ch36/02_compare.py out/eval_v2.json out/eval_v3.json
    uv run python ch36/02_compare.py out/eval_v2.json out/eval_v3.json --first 60
`--first N` looks at only the first N cases, to show what a small test set can and cannot tell.
"""
import sys

from aie.evalfiles import aligned, load_eval_cases, load_result
from aie.evalstats import mcnemar_exact, paired_bootstrap, paired_counts

if len(sys.argv) not in (3, 5):
    sys.exit("usage: 02_compare.py A.json B.json [--first N]")
a_result, b_result = load_result(sys.argv[1]), load_result(sys.argv[2])
a, b, ids = aligned(a_result, b_result)
if len(sys.argv) == 5:
    keep = int(sys.argv[4])
    a, b, ids = a[:keep], b[:keep], ids[:keep]
both, only_a, only_b, neither = paired_counts(a, b)
p = mcnemar_exact(only_a, only_b)
diff, low, high = paired_bootstrap(a, b)

print(f"{a_result['name']} (A) against {b_result['name']} (B) on {len(ids)} shared cases\n")
print(f"  both right      {both:>4}")
print(f"  only A right   {only_a:>4}")
print(f"  only B right   {only_b:>4}   <- only these two rows carry information")
print(f"  both wrong      {neither:>4}\n")
print(f"B minus A: {diff:+.1%}  (95% interval {low:+.1%} to {high:+.1%})")
print(f"exact McNemar p-value: {p:.4f}")
if p < 0.05:
    better = b_result["name"] if only_b > only_a else a_result["name"]
    print(f"=> the difference is unlikely to be luck; {better} is better on these cases.")
else:
    print("=> cannot tell them apart on these cases (the difference could be luck).")

regressed = [i for i, x, y in zip(ids, a, b) if x and not y]
if regressed:
    text = {c["id"]: c["text"] for c in load_eval_cases()}
    print(f"\nB is WORSE on {len(regressed)} cases A got right. Read some before you ship:")
    for case_id in regressed[:3]:
        print(f"  {case_id}: {text[case_id][:110]}...")
