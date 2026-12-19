"""Stop sequences and loop detection, shown on scripted replies. Offline."""
from aie.loopguard import LoopDetector, cut_at_stop

# [snip:stopdemo]
reply = ("Thought: check KEV.\nAction: kev_lookup\nAction Input: CVE-2099-0001\n"
         "Observation: {'in_kev': False}\nFinal Answer: Not urgent.")
print("raw reply  :", reply.count("\n") + 1, "lines, ends with:", reply.splitlines()[-1])
print("after stop :", cut_at_stop(reply).splitlines()[-1])
# [/snip]

# [snip:loopdemo]
guard = LoopDetector(max_repeats=2)
for step in range(1, 5):
    verdict = guard.check("kev_lookup", {"cve_id": "CVE-2099-0001"})
    print(f"step {step}:", verdict or "allowed")
# [/snip]
