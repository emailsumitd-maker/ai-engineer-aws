"""The Chapter 30 API, made ready for the internet: Cognito sign-in and per-user runs.

Nothing in api.py changes. Two thin layers are added around it:
  JwtGate      checks the caller's Cognito token, only approvers may approve, and tells the
               inner app WHO is calling (through a context variable);
  OwnedRunner  remembers who started each run, hides other people's runs (404, not 403, so
               ids cannot be probed), caps active runs per user, and records the approver's
               verified name instead of whatever the request body claims.
"""
import asyncio
import contextvars
import json
import re
import secrets
import time

from .api import build_app
from .jwt_auth import AuthError
from .runs import BadRequest, UnknownRun

current_user: contextvars.ContextVar = contextvars.ContextVar("current_user", default=None)
APPROVER_GROUP = "approvers"
APPROVE_PATH = re.compile(r"^/runs/[^/]+/approve$")


class OwnedRunner:
    def __init__(self, runner, max_active_per_user: int = 3):
        self.runner, self.max_active = runner, max_active_per_user
        self.owner: dict = {}

    def _user(self) -> dict:
        user = current_user.get()
        if user is None:                                  # a bug in the wiring: fail closed
            raise UnknownRun("no user")
        return user

    def _mine(self, run_id: str) -> None:
        if self.owner.get(run_id) != self._user()["sub"]:
            raise UnknownRun(run_id)

    # [snip:owned]
    def start(self, cve_id: str) -> str:
        sub = self._user()["sub"]
        mine = [rid for rid, who in self.owner.items() if who == sub]
        active = sum(self.runner.status(rid)["status"] in ("running", "waiting") for rid in mine)
        if active >= self.max_active:
            raise BadRequest(f"you already have {active} active runs; finish one first")
        run_id = self.runner.start(cve_id)
        self.owner[run_id] = sub
        return run_id
    # [/snip]

    def status(self, run_id: str) -> dict:
        self._mine(run_id)
        return self.runner.status(run_id)

    def events(self, run_id: str, after: int = 0) -> list:
        self._mine(run_id)
        return self.runner.events(run_id, after)

    # [snip:owned_resume]
    def resume(self, run_id: str, approved: bool, by: str) -> None:
        self._mine(run_id)
        user = self._user()
        self.runner.resume(run_id, approved, user.get("username") or user["sub"])   # not `by`
    # [/snip]


def _json_response(status: int, payload: dict, extra=()):
    body = json.dumps(payload).encode()
    headers = [(b"content-type", b"application/json"),
               (b"content-length", str(len(body)).encode()), *extra]
    return [{"type": "http.response.start", "status": status, "headers": headers},
            {"type": "http.response.body", "body": body}]


class JwtGate:
    """Pure ASGI middleware (no BaseHTTPMiddleware: it would buffer or break SSE streams)."""

    def __init__(self, inner, verifier, internal_token: str, log=lambda *a: None):
        self.inner, self.verifier, self.internal = inner, verifier, internal_token
        self.log = log

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] == "/health" or scope["method"] == "OPTIONS":
            return await self.inner(scope, receive, send)
        # [snip:gate_check]
        headers = dict(scope["headers"])
        sent = headers.get(b"authorization", b"").decode()
        try:
            if not sent.startswith("Bearer "):
                raise AuthError("no bearer token")
            claims = self.verifier.verify(sent[7:])
        except AuthError as exc:
            self.log("auth_denied", str(exc))
        # [/snip]
            for message in _json_response(401, {"error": "unauthorized"},
                                          [(b"www-authenticate", b"Bearer")]):
                await send(message)
            return
        # [snip:gate]
        groups = claims.get("cognito:groups") or []
        if scope["method"] == "POST" and APPROVE_PATH.match(scope["path"]) \
                and APPROVER_GROUP not in groups:
            self.log("approve_denied", claims["sub"])
            for message in _json_response(403, {"error": "approvers only"}):
                await send(message)
            return
        # [/snip]
        # hand the inner app the secret it expects, and remember who is calling
        scope = dict(scope, headers=[(k, v) for k, v in scope["headers"] if k != b"authorization"]
                     + [(b"authorization", f"Bearer {self.internal}".encode())])
        token = current_user.set({"sub": claims["sub"], "username": claims.get("username")})
        try:
            await self.inner(scope, receive, send)
        finally:
            current_user.reset(token)


def build_prod_app(runner, verifier, origins, max_active_per_user: int = 3,
                   keepalive_seconds: float = 15.0, log=lambda *a: None):
    internal = secrets.token_urlsafe(32)
    inner = build_app(OwnedRunner(runner, max_active_per_user), internal, origins)
    return SseKeepalive(JwtGate(inner, verifier, internal, log), keepalive_seconds)


class SseKeepalive:
    """Send an SSE comment line when a stream has been quiet, so a load balancer does not hang
    up on a slow step. (An Application Load Balancer closes connections idle for 60 s by
    default.) Lines starting with ':' are comments: browsers and parse_sse ignore them."""

    def __init__(self, inner, every: float = 15.0):
        self.inner, self.every = inner, every

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.inner(scope, receive, send)
        state = {"task": None, "last": time.monotonic()}

        # [snip:beat]
        async def beat():
            while True:
                await asyncio.sleep(self.every)
                if time.monotonic() - state["last"] >= self.every:
                    state["last"] = time.monotonic()
                    await send({"type": "http.response.body", "body": b": keepalive\n\n",
                                "more_body": True})
        # [/snip]

        def stop():
            if state["task"] is not None:
                state["task"].cancel()
                state["task"] = None

        # [snip:wrapped]
        async def wrapped(message):
            if message["type"] == "http.response.start":
                if dict(message["headers"]).get(b"content-type", b"").startswith(
                        b"text/event-stream"):
                    state["task"] = asyncio.create_task(beat())
            elif message["type"] == "http.response.body":
                state["last"] = time.monotonic()
                if not message.get("more_body"):
                    stop()
            await send(message)
        # [/snip]

        try:
            await self.inner(scope, receive, wrapped)
        finally:
            stop()
