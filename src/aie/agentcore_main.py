"""Entry point of the AgentCore container: serve /invocations and /ping on 0.0.0.0:8080."""
import os
from pathlib import Path

import uvicorn

from .agentcore_app import build_agentcore_app
from .runs import OfflineRunner

if __name__ == "__main__":
    app = build_agentcore_app(OfflineRunner(Path(os.getenv("TICKET_FILE", "/tmp/tickets.jsonl"))))
    uvicorn.run(app, host="0.0.0.0", port=8080, log_level="info")        # noqa: S104
