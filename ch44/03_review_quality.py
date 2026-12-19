"""Are approvals real reviews? Two made-up approval logs, one careful and one rubber-stamped. Offline."""
import random

from aie.governance import review_quality

rng = random.Random(44)
careful = [{"approved": rng.random() < 0.7, "seconds": rng.uniform(20, 120)} for _ in range(60)]
stamped = [{"approved": rng.random() < 0.99, "seconds": rng.uniform(0.8, 4)} for _ in range(60)]
for name, log in (("careful reviewers", careful), ("everyone presses Approve", stamped)):
    r = review_quality(log)
    print(f"{name}: {r['n']} decisions, {r['approved_pct']}% approved, "
          f"median {r['median_seconds']:.1f} s, {r['quick_pct']}% under 5 s")
    print(f"  -> {r['verdict']}\n")
