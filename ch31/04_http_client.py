"""Call the HTTP MCP server with and without the token. Runs against 03_http_server.py.

The `mcp` package version 2 uses the `httpx2` HTTP library; if the import below fails on your
install, run `uv run python -c "import mcp.client.streamable_http as s; print(s.httpx2)"`.
"""
import asyncio
import json
import os

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

URL = os.getenv("MCP_URL", "http://127.0.0.1:8001/mcp")


# [snip:run]
def connect(token: str):
    http = httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"})
    return Client(streamable_http_client(URL, http_client=http))


async def main() -> None:
    async with connect(os.environ["MCP_TOKEN"]) as client:
        tools = [t.name for t in (await client.list_tools()).tools]
        print("with the token   -> tools:", tools)
        result = await client.call_tool("cve_record", {"cve_id": "CVE-2099-0001"})
        print("                    product:", json.loads(result.content[0].text)["products"])
    try:
        async with connect("wrong-token-0000000000") as client:
            await client.list_tools()
        print("wrong token      -> UNEXPECTEDLY allowed")
    except BaseException as exc:                    # the error type varies; print what we got
        print("with a wrong token -> refused:", type(exc).__name__)
# [/snip]


asyncio.run(main())
