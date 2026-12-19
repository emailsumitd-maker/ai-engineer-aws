"""How much does the supervisor read with and without subagents? Runs offline.

Token numbers are ESTIMATES (characters / 4.7). The sample data is tiny, so the saving is
small here; with real records and long documents it grows. Measure on your own data.
"""
from aie.multiagent import Meter, supervisor_brief
from aie.ragkit import build

_, vec, kw = build()
ids = ["CVE-2099-0001", "CVE-2099-0002", "CVE-2099-0003", "CVE-2099-0004"]

# [snip:meter]
meters = {}
modes = (("single agent reads everything", False), ("supervisor + subagents", True))
for label, use_sub in modes:
    meter = Meter()
    briefs = [supervisor_brief(c, meter, vec, kw, subagents=use_sub) for c in ids]
    meters[label] = meter
    print(f"{label}:")
    print(f"  supervisor read ~{meter.reads['supervisor']} tokens for {len(ids)} CVEs")
# [/snip]
print()
sub = meters["supervisor + subagents"]
print("work done by specialists (their own contexts):",
      {k: v for k, v in sub.reads.items() if k != "supervisor"})
print("example briefing:", briefs[0]["cve_id"], briefs[0]["priority"], briefs[0]["hunt_leads"])
total = sum(sub.reads.values())
print(f"\nBUT total reading across all agents: ~{total} tokens, versus "
      f"~{meters['single agent reads everything'].reads['supervisor']} for one agent.")
print("Subagents shrink the supervisor's context; they do not make the whole job cheaper.")
