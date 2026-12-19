"""Drive the page logic against the real API on localhost, with no Streamlit and no AWS.

It starts the offline server from Chapter 30 on a free port in a background thread, then does
what the page does: start a run, read events, stop at the question, approve, read the rest.
"""
import tempfile
import threading
import time
from pathlib import Path

import uvicorn

from aie.api import build_app
from aie.chatview import Api, Chat
from aie.runs import OfflineRunner

TOKEN = "demo-token-1234567890"
server = uvicorn.Server(uvicorn.Config(
    build_app(OfflineRunner(Path(tempfile.mkdtemp()) / "tickets.jsonl"), TOKEN),
    host="127.0.0.1", port=0, log_level="error"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    time.sleep(0.05)
api = Api(f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}", TOKEN)

chat = Chat()
chat.start(api.start("CVE-2099-0001"), "CVE-2099-0001")
for event in api.events(chat.run_id, chat.last_id):
    chat.apply(*event)
print(f"1. stream ended: status={chat.status}, last event id={chat.last_id}")
print("   the page now shows:", chat.question)

api.approve(chat.run_id, True, "dana")
chat.status = "running"
for event in api.events(chat.run_id, chat.last_id):          # continues after last_id
    chat.apply(*event)
print(f"2. after Approve: status={chat.status}, last event id={chat.last_id}")
print("   last message:", chat.shown()[-1]["text"])

print("3. a wrong token:", end=" ")
try:
    Api(api.base, "wrong-token-wrong-token").start("CVE-2099-0001")
except Exception as exc:
    from aie.chatview import friendly_error
    print(friendly_error(exc))
server.should_exit = True
