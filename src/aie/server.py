"""Start the production API from environment variables (what a container does).

  COGNITO_REGION, COGNITO_POOL_ID, COGNITO_CLIENT_ID   which pool's tokens to accept
  ALLOWED_ORIGINS    comma-separated browser origins for CORS (the web app's address)
  RUNNER             "offline" (default: rule-based drafter, no model, no cost) or "live"
  PORT               8080 by default (the port ECS and AgentCore expect in this course)
Fails at start-up, loudly, if something is missing: better than failing on the first request.
"""
import os
import sys

from .api_prod import build_prod_app
from .jwt_auth import CognitoVerifier
from .obs import ObservedRunner, log_line

KEEP_ALIVE_SECONDS = 330        # must be LONGER than the load balancer's idle timeout (300 s)


# [snip:env]
def need(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        sys.exit(f"missing environment variable {name}")
    return value


def make_runner():
    kind = os.getenv("RUNNER", "offline")
    if kind == "offline":
        from pathlib import Path

        from .runs import OfflineRunner
        return OfflineRunner(Path(os.getenv("TICKET_FILE", "/tmp/tickets.jsonl")))
    if kind == "live":                                    # needs LangGraph + AWS
        from .live_graph import build_live_runner
        return build_live_runner()
    sys.exit(f"RUNNER must be offline or live, not {kind!r}")
# [/snip]


def make_app():
    verifier = CognitoVerifier(need("COGNITO_REGION"), need("COGNITO_POOL_ID"),
                               need("COGNITO_CLIENT_ID"))
    origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
    runner = ObservedRunner(make_runner(), emit=lambda line: print(line, flush=True))
    return build_prod_app(runner, verifier, origins,
                          log=lambda *a: print(log_line("auth", "warning", detail=list(a)),
                                               flush=True))


if __name__ == "__main__":
    # [snip:run]
    import uvicorn
    uvicorn.run(make_app(), host="0.0.0.0", port=int(os.getenv("PORT", "8080")),   # noqa: S104
                timeout_keep_alive=KEEP_ALIVE_SECONDS, proxy_headers=True,
                forwarded_allow_ips="*", log_level="info")
    # [/snip]
