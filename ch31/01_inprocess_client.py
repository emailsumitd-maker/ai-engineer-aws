"""Talk to the MCP server without a network: the client is given the server object. Runs offline."""
import asyncio
import json

from mcp import Client

from aie.mcp_cve import server
from aie.mcp_guard import audit_tools, fingerprint, tools_to_dicts


async def main() -> None:
    # [snip:run]
    async with Client(server) as client:
        listed = await client.list_tools()
        for tool in listed.tools:
            hints = tool.annotations
            print(f"tool {tool.name:<11} read_only={hints.read_only_hint} "
                  f"| {tool.description.splitlines()[0][:60]}")
        plain = tools_to_dicts(listed)
        print("audit findings:", audit_tools(plain), "| fingerprint:", fingerprint(plain)[:16])

        ok = await client.call_tool("epss_lookup", {"cve_id": "CVE-2099-0001"})
        data = json.loads(ok.content[0].text)
        print("\nepss_lookup -> score", data["score"], "percentile", data["percentile"])
        bad = await client.call_tool("epss_lookup", {"cve_id": "not-a-cve"})
        print("bad id      -> is_error:", bad.is_error)
        print("              message:", bad.content[0].text.split(": ", 1)[-1][:56])

        resource = await client.read_resource("cve://CVE-2099-0003/dossier")
        print("\nresource keys:", list(json.loads(resource.contents[0].text)))
        prompt = await client.get_prompt("triage_request", {"cve_id": "CVE-2099-0001"})
        print("prompt:", prompt.messages[0].content.text[:70], "...")
    # [/snip]


asyncio.run(main())
