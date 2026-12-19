"""The same agent behind the contract of Amazon Bedrock AgentCore Runtime.

From the AgentCore HTTP protocol contract: bind 0.0.0.0, port 8080; POST /invocations takes
JSON and answers application/json or text/event-stream (`data: {...}` lines); GET /ping answers
200 with {"status": "Healthy"}. AgentCore does the sign-in (a JWT authorizer or AWS SigV4), so
this app does not check tokens. The ARM64 container is built by the Dockerfile.agentcore.
Payloads: {"cve_id": "CVE-2099-0001"} starts a run; {"run_id": ..., "approved": true} resumes.
"""
import asyncio
import json

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Route

from .runs import BadRequest, UnknownRun

MAX_BODY = 4096


def build_agentcore_app(runner) -> Starlette:
    # [snip:contract]
    async def ping(request: Request):
        return JSONResponse({"status": "Healthy"})
    # [/snip]

    async def invocations(request: Request):
        raw = await request.body()
        if len(raw) > MAX_BODY:
            return JSONResponse({"error": "request body too large"}, status_code=400)
        try:
            data = json.loads(raw or b"{}")
            if not isinstance(data, dict):
                raise ValueError
            if "run_id" in data:
                if not isinstance(data.get("approved"), bool):
                    raise BadRequest("'approved' must be true or false")
                run_id = data["run_id"]
                seen = len(runner.events(run_id, 0))          # events the caller already has
                runner.resume(run_id, data["approved"], str(data.get("by", "agentcore-caller")))
            else:
                run_id = runner.start(str(data.get("cve_id", "")))
                seen = 0
        except BadRequest as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)
        except UnknownRun:
            return JSONResponse({"error": "no such run"}, status_code=404)
        except ValueError:
            return JSONResponse({"error": "body is not a valid JSON object"}, status_code=400)

        # [snip:stream]
        async def stream():
            sent = seen
            for _ in range(6000):                                    # at most about 5 minutes
                state = runner.status(run_id)["status"]
                batch = runner.events(run_id, sent)
                for event_id, name, payload in batch:
                    yield f"data: {json.dumps({'run_id': run_id, 'event': name, **payload})}\n\n"
                    sent = event_id
                if not batch and state != "running":
                    return
                await asyncio.sleep(0 if batch else 0.05)
        # [/snip]

        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache"})

    return Starlette(routes=[Route("/ping", ping), Route("/invocations", invocations,
                                                         methods=["POST"])])
