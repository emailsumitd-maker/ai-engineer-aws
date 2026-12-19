"""Call the running dev server like a client would, and show what each caller gets. Runs offline.

Start `uv run python ch34/02_dev_server.py` in another terminal, copy the two tokens it prints
into the environment variables USER_TOKEN and APPROVER_TOKEN, then run this file.
Only the standard library is used.
"""
import json
import os
import urllib.error
import urllib.request

BASE = os.getenv("API_URL", "http://127.0.0.1:8000")


def call(method, path, token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(BASE + path, data=data, method=method)
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode()


user, approver = os.environ["USER_TOKEN"], os.environ["APPROVER_TOKEN"]
# [snip:calls]
CVE = {"cve_id": "CVE-2099-0001"}
print("health, no token          ", call("GET", "/health")[0])
print("start a run, no token     ", call("POST", "/runs", None, CVE)[0])
junk = call("POST", "/runs", "not-a-token", CVE)
print("start a run, junk token   ", junk[0])
status, text = call("POST", "/runs", user, CVE)
run_id = json.loads(text)["run_id"]
print("start a run, dana         ", status, run_id)
status, text = call("GET", f"/runs/{run_id}/events", user)
names = [ln[7:] for ln in text.splitlines() if ln.startswith("event: ")]
print("events (SSE), dana        ", status, names)
other = call("GET", f"/runs/{run_id}", approver)[0]
print("status as another user    ", other, "(rita did not start it)")
answer = {"approved": True}
print("approve as dana           ", call("POST", f"/runs/{run_id}/approve", user, answer)[0])
# [/snip]
