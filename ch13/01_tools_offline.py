"""Call the tools directly. No model, no AWS, no cost."""
import json

from aie.lc_tools import CVE_TOOLS

for t in CVE_TOOLS:
    print(f"{t.name:<14} args={list(t.args)}")

print(json.dumps(CVE_TOOLS[0].invoke({"cve_id": "CVE-2099-0001"}), indent=2))
print(CVE_TOOLS[3].invoke({"keywords": "exploit public facing application"}))

try:
    CVE_TOOLS[0].invoke({"cve_id": "not-a-cve"})
except Exception as exc:  # the schema rejects it before your function runs
    print("rejected:", type(exc).__name__)
