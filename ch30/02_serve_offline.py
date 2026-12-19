"""Serve the approval API on http://127.0.0.1:8000 with the offline workflow. Runs offline.

The token comes from the API_TOKEN environment variable (or is made up and printed once).
It listens on 127.0.0.1 ONLY, so nothing else on your network can reach it.
"""
import os
import secrets

import uvicorn

from aie import config
from aie.api import build_app
from aie.runs import OfflineRunner

token = os.environ.get("API_TOKEN") or secrets.token_urlsafe(24)
if "API_TOKEN" not in os.environ:
    print("API_TOKEN not set; using a temporary token:", token)
app = build_app(OfflineRunner(config.OUT_DIR / "ch30_tickets.jsonl"), token)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8000")), log_level="info")
