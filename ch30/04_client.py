"""A command-line client for the approval API: start, watch the stream, approve, continue.

Standard library only. Usage:  python ch30/04_client.py CVE-2099-0001 [--auto yes|no]
Needs the server from 02_serve_offline.py and the same API_TOKEN in your environment.
"""
import json
import os
import sys
import urllib.request

BASE = os.getenv("API_URL", "http://127.0.0.1:8000")
TOKEN = os.environ["API_TOKEN"]


def call(method: str, path: str, body: dict = None, last_id: int = 0):
    headers = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
    if last_id:
        headers["Last-Event-ID"] = str(last_id)
    data = json.dumps(body).encode() if body is not None else None
    return urllib.request.urlopen(urllib.request.Request(BASE + path, data=data, method=method,
                                                         headers=headers), timeout=30)


# [snip:stream]
def stream(run_id: str, last_id: int):
    """Yield (id, event, data) one at a time as the server sends them."""
    event = {}
    with call("GET", f"/runs/{run_id}/events", last_id=last_id) as response:
        for raw in response:
            line = raw.decode().rstrip("\n")
            if line:
                key, _, value = line.partition(": ")
                event[key] = value
            elif event:
                yield int(event["id"]), event["event"], json.loads(event["data"])
                event = {}
# [/snip]


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    auto = sys.argv[sys.argv.index("--auto") + 1] if "--auto" in sys.argv else None
    cve = args[0] if args else "CVE-2099-0001"
    run_id = json.load(call("POST", "/runs", {"cve_id": cve}))["run_id"]
    print("run", run_id)
    last_id, question = 0, None
    for last_id, name, data in stream(run_id, last_id):
        print(f"  [{last_id}] {name}: {json.dumps(data)[:110]}")
        if name == "interrupt":
            question = data.get("question")
    if question is None:
        return                                          # finished with no approval needed
    answer = auto or input(f"{question} [yes/no] ").strip().lower()
    call("POST", f"/runs/{run_id}/approve",
         {"approved": answer.startswith("y"), "by": os.getenv("USERNAME", "me")}).close()
    # reconnect with Last-Event-ID: only the NEW events arrive
    for last_id, name, data in stream(run_id, last_id):
        print(f"  [{last_id}] {name}: {json.dumps(data)[:110]}")

if __name__ == "__main__":
    main()
