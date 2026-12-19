"""The MCP wire protocol in miniature: JSON-RPC 2.0 messages for tools, handled by hand.

This is NOT the real SDK. It shows what the SDK sends and receives, so the protocol stops
being magic. The message shapes follow the MCP specification: `initialize`, the
`notifications/initialized` notification, `tools/list` and `tools/call`.
"""
import json

PROTOCOL_VERSION = "2025-06-18"


class MiniServer:
    """Handles one JSON-RPC message at a time. Tools are plain functions."""

    def __init__(self, name: str, tools: dict):
        self.name = name
        self.tools = tools                      # {tool_name: (description, schema, function)}
        self.ready = False

    def handle(self, line: str):
        """One line of JSON in, one line of JSON out (or None for a notification)."""
        msg = json.loads(line)
        method, mid = msg.get("method"), msg.get("id")
        if mid is None:                         # a notification: no id, no reply
            if method == "notifications/initialized":
                self.ready = True
            return None
        if method == "initialize":
            return self._ok(mid, {"protocolVersion": PROTOCOL_VERSION,
                                  "capabilities": {"tools": {}},
                                  "serverInfo": {"name": self.name, "version": "0.1"}})
        if not self.ready:
            return self._err(mid, -32002, "server not initialized")
        if method == "tools/list":
            listed = [{"name": n, "description": d, "inputSchema": s}
                      for n, (d, s, _) in self.tools.items()]
            return self._ok(mid, {"tools": listed})
        if method == "tools/call":
            return self._call(mid, msg.get("params", {}))
        return self._err(mid, -32601, f"method not found: {method}")

    def _call(self, mid, params):
        name = params.get("name")
        if name not in self.tools:
            return self._err(mid, -32602, f"unknown tool: {name}")
        try:
            result = self.tools[name][2](**params.get("arguments", {}))
            return self._ok(mid, {"content": [{"type": "text", "text": json.dumps(result)}],
                                  "isError": False})
        except ValueError as exc:               # a tool problem: the MODEL gets to read it
            return self._ok(mid, {"content": [{"type": "text", "text": str(exc)}],
                                  "isError": True})

    @staticmethod
    def _ok(mid, result):
        return json.dumps({"jsonrpc": "2.0", "id": mid, "result": result})

    @staticmethod
    def _err(mid, code, message):
        return json.dumps({"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}})


def request(mid: int, method: str, params: dict | None = None) -> str:
    return json.dumps({"jsonrpc": "2.0", "id": mid, "method": method, "params": params or {}})


def notification(method: str) -> str:
    return json.dumps({"jsonrpc": "2.0", "method": method})
