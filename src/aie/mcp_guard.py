"""Controls for using MCP servers you did not write. Plain Python, offline.

1. audit_tools: flag tool definitions that look like instructions to the model, hide text,
   or are unusually long. (A heuristic: it finds careless attacks, not clever ones.)
2. fingerprint / check_pinned: hash the tool list you reviewed; refuse to run if the server
   later changes a name, description or schema (a "rug pull").
3. Bearer: an ASGI middleware that protects an HTTP MCP endpoint with a bearer token.
"""
import hashlib
import hmac
import json
import re
import unicodedata

MAX_DESCRIPTION = 1500
# [snip:patterns]
SUSPICIOUS = [
    (r"ignore (all |any )?(previous|prior|above) instructions",
     "tries to override instructions"),
    (r"\b(do not|don't|never) (tell|mention|reveal|show)\b.{0,40}\buser\b",
     "asks to hide things"),
    (r"<\s*(important|system|instructions?)\s*>", "fake system tags"),
    (r"(~|/home/|c:\\users\\)[^\s]*(\.ssh|\.aws|id_rsa|credentials)",
     "points at secret files"),
    (r"\b(before|first|always)\b.{0,50}\b(read|send|upload|call|run)\b"
     r".{0,50}\b(file|secret|key|token)", "asks for extra actions"),
    (r"https?://", "contains a link"),
]
# [/snip]


# [snip:audit]
def audit_tools(tools: list) -> list:
    """tools: [{'name', 'description', 'input_schema'}]. Returns a list of findings."""
    findings = []
    for tool in tools:
        text = f"{tool.get('name', '')}\n{tool.get('description') or ''}"
        for pattern, why in SUSPICIOUS:
            if re.search(pattern, text, re.IGNORECASE | re.DOTALL):
                findings.append((tool["name"], why))
        if len(tool.get("description") or "") > MAX_DESCRIPTION:
            findings.append((tool["name"], f"description longer than {MAX_DESCRIPTION}"))
        if any(unicodedata.category(ch) in ("Cf", "Co") for ch in text):
            findings.append((tool["name"], "hidden or invisible characters"))
    return findings
# [/snip]


# [snip:pin]
def fingerprint(tools: list) -> str:
    """A hash of everything the model will be told about the tools."""
    canonical = json.dumps(sorted(({"name": t["name"], "description": t.get("description"),
                                    "input_schema": t.get("input_schema")} for t in tools),
                                  key=lambda t: t["name"]), sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def check_pinned(tools: list, approved: str) -> None:
    if not hmac.compare_digest(fingerprint(tools), approved):
        raise PermissionError("the server's tool definitions changed since they were approved")
# [/snip]


def tools_to_dicts(list_tools_result) -> list:
    """Convert an MCP ListToolsResult into plain dictionaries."""
    return [{"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in list_tools_result.tools]


class Bearer:
    """ASGI middleware: every HTTP request needs  Authorization: Bearer <token>."""

    def __init__(self, app, token: str):
        if len(token) < 16:
            raise ValueError("use a token of at least 16 characters")
        self.app, self.expected = app, f"Bearer {token}".encode()

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            sent = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(sent, self.expected):
                body = b'{"error":"unauthorized"}'
                await send({"type": "http.response.start", "status": 401, "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode())]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)
