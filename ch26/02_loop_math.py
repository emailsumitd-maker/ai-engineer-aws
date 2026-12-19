"""Does a retry loop help? The arithmetic, and a simulation that agrees. Runs offline.

ASSUMPTION: each draft is wrong with probability p, INDEPENDENT of earlier drafts. Real models
often repeat the same mistake, so reality is worse than these numbers. Measure your own.
"""
import random

from aie import config
from aie.minigraph import END, START, MiniGraph
from aie.triage_graph import MAX_DRAFTS, TriageState, rule_drafter, wire


# [snip:math]
def escalation_rate(p: float, drafts: int = MAX_DRAFTS) -> float:
    return p ** drafts                       # all drafts must fail


def expected_drafts(p: float, drafts: int = MAX_DRAFTS) -> float:
    return sum(p ** k for k in range(drafts))   # 1 + p + p^2 + ...
# [/snip]


def simulated(p: float, runs: int = 2000, seed: int = 7) -> tuple:
    rng = random.Random(seed)
    path = config.OUT_DIR / "ch20_sim_tickets.jsonl"

    def noisy(evidence, problems):
        d = rule_drafter(evidence, problems)
        if rng.random() < p:
            d["priority"] = "low" if d["priority"] != "low" else "urgent"
        return d

    graph = wire(MiniGraph(TriageState), START, END, noisy, ticket_path=path).compile()
    escalated = drafts = 0
    for _ in range(runs):
        out = graph.invoke({"cve_id": "CVE-2099-0001"})
        escalated += out["status"] == "escalated"
        drafts += out["drafts"]
    path.unlink(missing_ok=True)
    return escalated / runs, drafts / runs


# [snip:table]
print(f"{'p(wrong)':>9} {'no retry':>9} {'with loop':>10} {'formula':>8} {'sim drafts':>11} "
      f"{'formula':>8}")
for p in (0.05, 0.2, 0.4):
    esc, avg = simulated(p)
    print(f"{p:>9.2f} {p:>9.1%} {esc:>10.1%} {escalation_rate(p):>8.1%} {avg:>11.2f} "
          f"{expected_drafts(p):>8.2f}")
print("\nThe loop turns a 20% error rate into about 1% escalations, IF failures are independent.")
# [/snip]
