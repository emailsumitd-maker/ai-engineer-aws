"""A small web API (Starlette) that starts runs and streams their events as SSE.

Routes (all need  Authorization: Bearer <token>):
  POST /runs                  {"cve_id": "CVE-2099-0001"}      -> {"run_id": ...}
  GET  /runs/{id}             status
  GET  /runs/{id}/events      SSE stream; send Last-Event-ID to continue after a reconnect
  POST /runs/{id}/approve     {"approved": true, "by": "dana"} -> 202
GET /health needs no token. FastAPI is built on Starlette; the same handlers work there.
"""
import asyncio
import hmac
import json
import time

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Route

from .runs import BadRequest, UnknownRun
from .sse import format_sse

MAX_BODY = 4096
MAX_STREAM_SECONDS = 300
HEADERS = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"}


def build_app(runner, token: str, origins=("http://localhost:8501",)) -> Starlette:
    if len(token) < 16:
        raise ValueError("use a token of at least 16 characters")

    # [snip:auth]
    def denied(request: Request):
        sent = request.headers.get("authorization", "")
        ok = hmac.compare_digest(sent.encode(), f"Bearer {token}".encode())
        return None if ok else JSONResponse({"error": "unauthorized"}, status_code=401)
    # [/snip]

    async def body(request: Request) -> dict:
        raw = await request.body()
        if len(raw) > MAX_BODY:
            raise BadRequest("request body too large")
        try:
            data = json.loads(raw or b"{}")
        except ValueError:
            raise BadRequest("body is not valid JSON")
        if not isinstance(data, dict):
            raise BadRequest("body must be a JSON object")
        return data

    def guarded(handler):
        async def wrapper(request: Request):
            if (response := denied(request)) is not None:
                return response
            try:
                return await handler(request)
            except BadRequest as exc:
                return JSONResponse({"error": str(exc)}, status_code=400)
            except UnknownRun:
                return JSONResponse({"error": "no such run"}, status_code=404)
        return wrapper

    async def health(request: Request):
        return JSONResponse({"ok": True})

    async def create_run(request: Request):
        data = await body(request)
        return JSONResponse({"run_id": runner.start(str(data.get("cve_id", "")))},
                            status_code=201)

    async def run_status(request: Request):
        return JSONResponse(runner.status(request.path_params["run_id"]))

    async def approve(request: Request):
        data = await body(request)
        if not isinstance(data.get("approved"), bool):
            raise BadRequest("'approved' must be true or false")
        runner.resume(request.path_params["run_id"], data["approved"], data.get("by", "unknown"))
        return JSONResponse({"accepted": True}, status_code=202)

    # [snip:stream]
    async def events(request: Request):
        run_id = request.path_params["run_id"]
        try:
            after = int(request.headers.get("last-event-id", "0"))
        except ValueError:
            raise BadRequest("Last-Event-ID must be a number")
        runner.status(run_id)                                # raises UnknownRun before streaming

        async def stream():
            """Send events as they appear. Stop when the run is waiting, done or failed and
            everything has been sent. Status is read BEFORE the events, so none are missed."""
            sent, deadline = after, time.monotonic() + MAX_STREAM_SECONDS
            while time.monotonic() < deadline:
                state = runner.status(run_id)["status"]
                batch = runner.events(run_id, sent)
                for event_id, name, data in batch:
                    yield format_sse(event_id, name, data)
                    sent = event_id
                if not batch and state != "running":
                    return
                await asyncio.sleep(0 if batch else 0.05)
        return StreamingResponse(stream(), media_type="text/event-stream", headers=HEADERS)
    # [/snip]

    routes = [
        Route("/health", health),
        Route("/runs", guarded(create_run), methods=["POST"]),
        Route("/runs/{run_id}", guarded(run_status), methods=["GET"]),
        Route("/runs/{run_id}/events", guarded(events), methods=["GET"]),
        Route("/runs/{run_id}/approve", guarded(approve), methods=["POST"]),
    ]
    cors = Middleware(CORSMiddleware, allow_origins=list(origins), allow_methods=["GET", "POST"],
                      allow_headers=["Authorization", "Content-Type", "Last-Event-ID"])
    return Starlette(routes=routes, middleware=[cors])
