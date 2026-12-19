"""Run the production API on your computer with a pretend Cognito. Runs offline.

It prints two ready-made tokens (an ordinary user and an approver) valid for 8 hours, so the
web app of Chapter 43 can be built without AWS. Tokens are printed to YOUR terminal only.
Never expose this server beyond 127.0.0.1.
"""
import os
from pathlib import Path

import uvicorn

from aie.api_prod import build_prod_app
from aie.devauth import DevIssuer
from aie.runs import OfflineRunner

# [snip:app]
issuer = DevIssuer()
app = build_prod_app(OfflineRunner(Path(os.getenv("TICKET_FILE", "out/ch34_tickets.jsonl"))),
                     issuer.verifier(), ["http://localhost:8501"], keepalive_seconds=15)
# [/snip]

if __name__ == "__main__":
    print("user     :", issuer.mint("dana", minutes=480))
    print("approver :", issuer.mint("rita", groups=["approvers"], minutes=480))
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8000")), log_level="warning")
