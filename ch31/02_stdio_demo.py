"""Start the server as a SUBPROCESS and talk to it over stdin/stdout (the stdio transport).

This is how desktop apps and editors run local MCP servers. Runs offline.
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

SRC = str(Path(__file__).resolve().parents[1] / "src")
# [snip:run]
params = StdioServerParameters(command=sys.executable, args=["-m", "aie.mcp_cve"],
                               env={"PYTHONPATH": SRC, "PATH": os.environ.get("PATH", "")})


async def main() -> None:
    async with Client(params) as client:
        names = [t.name for t in (await client.list_tools()).tools]
        print("server started as a subprocess; tools:", names)
        result = await client.call_tool("kev_lookup", {"cve_id": "CVE-2099-0002"})
        data = json.loads(result.content[0].text)
        print("kev_lookup -> in_kev:", data["in_kev"], "| due:", data["due_date"])
# [/snip]


asyncio.run(main())
