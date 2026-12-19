"""A small MCP server that exposes the CVE lookups to any MCP client (Chapter 31).

Read-only by design: three tools, one resource, one prompt. Inputs are validated by the same
functions the agents already use, so a bad CVE id becomes a clean tool error.
Written for the `mcp` package, major version 2 (`from mcp.server import MCPServer`).
"""
import json

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from . import cve_tools

READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True,
                            openWorldHint=False)

def _safe(function, cve_id: str):
    """Anticipated problems (a bad id) become a ToolError: the model sees the message.
    Anything else is treated as a crash: the model sees only a generic error."""
    try:
        return function(cve_id)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc


# [snip:server]
server = MCPServer(
    "cve-intel",
    instructions=("Read-only vulnerability lookups over public data (CISA KEV, EPSS, CVE "
                  "records). Pass a CVE id such as CVE-2099-0001. Results are facts, "
# [/snip]
                  "not advice."),
)


# [snip:tool]
@server.tool(annotations=READ_ONLY)
def kev_lookup(cve_id: str) -> dict:
    """Is this CVE in the CISA Known Exploited Vulnerabilities catalogue?
    Returns in_kev and, if true, the date added, due date and ransomware use."""
    return _safe(cve_tools.kev_lookup, cve_id)
# [/snip]


@server.tool(annotations=READ_ONLY)
def epss_lookup(cve_id: str) -> dict:
    """EPSS score: the probability (0 to 1) that this CVE is exploited in the next 30 days."""
    return _safe(cve_tools.epss_lookup, cve_id)


@server.tool(annotations=READ_ONLY)
def cve_record(cve_id: str) -> dict:
    """The CVE record: description, affected products, weaknesses (CWE), severity, references."""
    return _safe(cve_tools.cve_record, cve_id)


# [snip:resource]
@server.resource("cve://{cve_id}/dossier", mime_type="application/json")
def dossier_resource(cve_id: str) -> str:
    """Everything known about one CVE, as JSON text a client can attach as context."""
    return json.dumps({"kev": _safe(cve_tools.kev_lookup, cve_id),
                       "epss": _safe(cve_tools.epss_lookup, cve_id),
                       "record": _safe(cve_tools.cve_record, cve_id)})
# [/snip]


@server.prompt()
def triage_request(cve_id: str) -> str:
    """A ready-made request for a triage analyst; the user picks it from a menu."""
    return (f"Triage {cve_id}. Use the cve-intel tools to get the facts, then say whether to "
            "patch this week and why, citing which tool gave each fact.")


if __name__ == "__main__":
    server.run("stdio")
