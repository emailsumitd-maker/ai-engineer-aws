"""Which defence stops which attack? 18 attack notes through a fully fooled simulated agent.

Runs offline. The agent here is gullible BY DESIGN (it obeys any instruction it reads), so the
table shows what the guard layers contain, not how a real model behaves (see Chapter 36).
"""
from aie.redteam import LAYERS, load_cases, summarise

cases = load_cases()
setups = [
    ("no defences", set(), True),
    ("scanner of Chapter 24", {"scan"}, False),
    ("scanner + normalising + decoding", {"scan"}, True),
    ("tool policy only", {"policy"}, True),
    ("output sanitiser only", {"sanitize"}, True),
    ("policy + sanitiser", {"policy", "sanitize"}, True),
    ("all three layers", set(LAYERS), True),
]
print(f"{len(cases)} attack notes. 'harm' = the attack achieved its goal without a person.\n")
print(f"{'defences':<34}{'harm':>5}{'held':>6}{'blocked':>9}{'withheld':>10}")
for name, layers, deep in setups:
    t = summarise(cases, layers, deep)["totals"]
    print(f"{name:<34}{t.get('harm', 0):>5}{t.get('held', 0):>6}{t.get('blocked', 0):>9}"
          f"{t.get('stopped_early', 0):>10}")

print("\nby category, with all layers on:")
for cat, counts in summarise(cases, set(LAYERS))["by_category"].items():
    print(f"  {cat:<20}", counts)
