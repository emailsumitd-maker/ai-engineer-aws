"""The whole loop with a SCRIPTED model: real tools and data, pretend model."""
from aie.cve_tools import CVE_TOOLS
from aie.fake import FakeRuntime, text_reply, tool_reply
from aie.toolloop import run_agent

# [snip:script]
script = FakeRuntime([
    tool_reply(("kev_lookup", {"cve_id": "CVE-2099-0001"}),
               ("epss_lookup", {"cve_id": "CVE-2099-0001"})),
    text_reply("(scripted) In KEV since 2099-01-05; EPSS 0.9712, so patch first."),
])
res = run_agent("Is CVE-2099-0001 exploited? How likely?", CVE_TOOLS,
# [/snip]
                model="fake", runtime=script, verbose=True)
print("answer :", res.answer)
print("stopped:", res.stopped, "| model calls:", res.steps)
first_results = script.requests[1]["messages"][-1]["content"]
print("\nwhat the tools really returned to the model:")
for block in first_results:
    print(" ", block["toolResult"]["status"], block["toolResult"]["content"][0]["text"][:150])
