"""A tiny ASGI test client (the usual TestClient needs httpx, which the course does not use)."""
import asyncio
import json


async def call(app, method: str, path: str, body=b"", headers=None):
    """Returns (status, headers dict, body bytes)."""
    if isinstance(body, (dict, list)):
        body = json.dumps(body).encode()
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
             "method": method, "path": path, "raw_path": path.encode(), "query_string": b"",
             "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
             "server": ("test", 80), "client": ("127.0.0.1", 1), "scheme": "http",
             "root_path": ""}
    delivered = False

    async def receive():
        nonlocal delivered
        if not delivered:
            delivered = True
            return {"type": "http.request", "body": body, "more_body": False}
        await asyncio.Event().wait()                 # a client that never disconnects

    sent = []

    async def send(message):
        sent.append(message)

    await app(scope, receive, send)
    start = next(m for m in sent if m["type"] == "http.response.start")
    headers_out = {k.decode().lower(): v.decode() for k, v in start["headers"]}
    payload = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return start["status"], headers_out, payload


def run(coro):
    return asyncio.run(coro)
