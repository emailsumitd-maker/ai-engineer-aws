"""Watch the MCP messages: what a client and server really say to each other. Runs offline."""
import json

from aie import cve_tools
from aie.minimcp import MiniServer, notification, request

SCHEMA = {"type": "object", "properties": {"cve_id": {"type": "string"}}, "required": ["cve_id"]}
server = MiniServer("cve-intel", {
    "epss_lookup": ("EPSS score for a CVE.", SCHEMA, cve_tools.epss_lookup)})

# [snip:wire]
def show(direction: str, text: str | None) -> None:
    if text:
        print(f"{direction} {json.dumps(json.loads(text))[:88]}")

for line in [
    request(1, "tools/list"),                                   # too early: not initialized
    request(2, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "demo", "version": "0"}}),
    notification("notifications/initialized"),                  # no id, so no reply
    request(3, "tools/list"),
    request(4, "tools/call", {"name": "epss_lookup", "arguments": {"cve_id": "CVE-2099-0001"}}),
    request(5, "tools/call", {"name": "epss_lookup", "arguments": {"cve_id": "oops"}}),
]:
    show("->", line)
    show("<-", server.handle(line))
# [/snip]
