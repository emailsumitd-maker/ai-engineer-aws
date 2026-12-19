"""The agent loop as a graph, with real CVE tools and a scripted model. Offline."""
import json

from aie.cve_tools import epss_lookup, kev_lookup
from aie.miniagent import call, run, say, scripted

# [snip:trace]
TOOLS = {"kev_lookup": kev_lookup, "epss_lookup": epss_lookup}
model = scripted(
    call("kev_lookup", cve_id="CVE-2099-0001"),
    call("epss_lookup", cve_id="not-a-cve"),                 # a bad argument, on purpose
    say("In KEV since 2099-01-05, so patch first. EPSS lookup failed on a bad ID."),
)
state = run("Should I patch CVE-2099-0001?", model, TOOLS)
for m in state["messages"][1:]:
    body = m["content"] or m.get("tool_calls")
    print(f"{m['role']:9} {str(body)[:92]}")
print("model steps:", state["steps"])
# [/snip]
