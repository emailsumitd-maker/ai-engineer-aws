"""A LangChain agent that uses the MCP server's tools. Needs Bedrock and
the langchain-mcp-adapters package.

    uv add langchain-mcp-adapters
If uv reports a conflict with the `mcp` version, see the chapter.
Cost: about 2 to 4 model calls.
"""
import asyncio
import os
import sys
from pathlib import Path

from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient

from aie.models import chat
from aie.prompts import load_prompt

SRC = str(Path(__file__).resolve().parents[1] / "src")


async def main() -> None:
    # [snip:agent]
    client = MultiServerMCPClient({
        "cve-intel": {                              # a local server started as a subprocess
            "transport": "stdio",
            "command": sys.executable,
            "args": ["-m", "aie.mcp_cve"],
            "env": {"PYTHONPATH": SRC, "PATH": os.environ.get("PATH", "")},
        },
        # a remote server would look like this (uncomment after running 03_http_server.py):
        # "cve-intel-http": {
        #     "transport": "http", "url": "http://127.0.0.1:8001/mcp",
        #     "headers": {"Authorization": "Bearer " + os.environ["MCP_TOKEN"]}},
    })
    tools = await client.get_tools()
    print("tools from MCP:", [t.name for t in tools])
    agent = create_agent(chat("smart"), tools, system_prompt=load_prompt("analyst_system"))
    question = "Should we patch CVE-2099-0001 now?"
    result = await agent.ainvoke({"messages": [{"role": "user", "content": question}]})
    print(result["messages"][-1].text)
    # [/snip]


asyncio.run(main())
