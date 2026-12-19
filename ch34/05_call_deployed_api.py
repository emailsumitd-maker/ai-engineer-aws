"""Call the DEPLOYED API with the saved token. Needs the stack.

    $env:API_URL = "http://<the ApiUrl that CDK printed>"
    uv run python ch34/05_call_deployed_api.py CVE-2099-0001
The URL is plain HTTP in this lab, so use a throw-away user and tear the stack down today.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

base = os.environ.get("API_URL") or sys.exit("set API_URL first")
cve = sys.argv[1] if len(sys.argv) > 1 else "CVE-2099-0001"
token = Path("out/access_token.txt").read_text(encoding="utf-8").strip()


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(base + path, data=data, method=method,
                                     headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=330) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode()


status, text = call("POST", "/runs", {"cve_id": cve})
print("start:", status, text)
run_id = json.loads(text)["run_id"]
status, text = call("GET", f"/runs/{run_id}/events")
print("events:", status)
for line in text.splitlines():
    if line.startswith(("event:", "data:")):
        print("  ", line)
