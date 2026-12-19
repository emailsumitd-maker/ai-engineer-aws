"""Serve the MCP server over Streamable HTTP with a bearer token. Runs offline.

Listens on 127.0.0.1 only. The MCP endpoint is http://127.0.0.1:8001/mcp
"""
import os
import secrets

import uvicorn

from aie.mcp_cve import server
from aie.mcp_guard import Bearer

token = os.environ.get("MCP_TOKEN") or secrets.token_urlsafe(24)
if "MCP_TOKEN" not in os.environ:
    print("MCP_TOKEN not set; using a temporary token:", token)

app = Bearer(server.streamable_http_app(), token)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8001")), log_level="warning")
