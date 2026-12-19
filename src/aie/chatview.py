"""The logic behind the chat page, kept apart from the page so it can be tested.

A Streamlit page re-runs its whole script on every click. So the page must not hold the
conversation in ordinary variables. This module holds the conversation in one plain object
(`Chat`) that the page keeps in `st.session_state`, and turns each server event into a change of
that object. Nothing here imports Streamlit.
"""
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import requests

CVE_ID = re.compile(r"^CVE-\d{4}-\d{4,}$")


# [snip:parse]
def parse_events(lines):
    """Turn the lines of a server-sent-events response into (id, event, data) tuples."""
    event = {}
    for raw in lines:
        line = raw.decode() if isinstance(raw, bytes) else raw
        if line:
            key, _, value = line.partition(": ")
            event[key] = value
        elif event:
            yield int(event["id"]), event["event"], json.loads(event["data"])
            event = {}
# [/snip]


# [snip:safe]
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
BARE_URL = re.compile(r"https?://\S+")


def safe_text(text: str) -> str:
    """Show model text without anything that fetches or clicks by itself.

    A markdown image is loaded by the browser the moment it is drawn, so an attacker who
    controls the text can send data in its address. Links are shown as text, not made clickable.
    """
    text = IMAGE.sub("[image removed]", text)
    text = LINK.sub(lambda m: f"{m.group(1)} ({m.group(2).replace('://', ':// ')})", text)
    return BARE_URL.sub(lambda m: m.group(0).replace("://", ":// "), text)
# [/snip]


@dataclass
class Chat:
    """Everything the page needs to draw the conversation again after a re-run."""
    messages: list = field(default_factory=list)    # raw text; draw with shown(), not directly
    steps: list = field(default_factory=list)       # one line per finished step
    run_id: str = ""
    last_id: int = 0                                # last event seen: where to continue from
    question: str = ""                              # set while the run waits for a person
    status: str = "idle"                            # idle | running | waiting | done | failed

    # [snip:apply]
    def apply(self, event_id: int, name: str, data: dict) -> None:
        """Change the chat to reflect one server event."""
        self.last_id = max(self.last_id, event_id)
        if name == "step":
            self.steps.append(safe_text(str(data.get("note") or data.get("node", ""))))
        elif name == "token":
            self._append_assistant(str(data.get("text", "")), stream=True)
        elif name == "interrupt":
            self.question, self.status = safe_text(str(data.get("question", ""))), "waiting"
        elif name == "result":
            self._append_assistant(describe_result(data))
            self.question = ""
        elif name == "error":
            self._append_assistant("Something went wrong: " + str(data.get("message")))
            self.status = "failed"
        elif name == "done" and self.status != "waiting":
            self.status = "failed" if self.status == "failed" else "done"
    # [/snip]

    def shown(self) -> list:
        """The messages as the page draws them: cleaned as a WHOLE, never piece by piece.

        Model text arrives in small chunks, and an image address can be cut anywhere. Cleaning
        each chunk would miss it; cleaning the joined text, every time, cannot.
        """
        return [{"role": m["role"], "text": safe_text(m["text"])} for m in self.messages]

    def _append_assistant(self, text: str, stream: bool = False) -> None:
        if stream and self.messages and self.messages[-1].get("streaming"):
            self.messages[-1]["text"] += text
        else:
            self.messages.append({"role": "assistant", "text": text, "streaming": stream})

    def start(self, run_id: str, cve_id: str) -> None:
        self.messages.append({"role": "user", "text": cve_id})
        self.run_id, self.last_id, self.status = run_id, 0, "running"
        self.steps, self.question = [], ""


def describe_result(data: dict) -> str:
    parts = [f"{k}: {v}" for k, v in data.items() if v not in (None, "")]
    return "; ".join(parts) or "finished"


# [snip:client]
class Api:
    """The five calls the page makes. The token is sent on every request, never shown."""

    def __init__(self, base: str, token: str, timeout: float = 30.0):
        self.base, self.timeout = base.rstrip("/"), timeout
        self.headers = {"Authorization": f"Bearer {token}"}

    def start(self, cve_id: str) -> str:
        r = requests.post(f"{self.base}/runs", json={"cve_id": cve_id},
                          headers=self.headers, timeout=self.timeout)
        r.raise_for_status()
        return r.json()["run_id"]

    def events(self, run_id: str, last_id: int = 0):
        headers = {**self.headers, "Last-Event-ID": str(last_id)}
        with requests.get(f"{self.base}/runs/{run_id}/events", headers=headers,
                          stream=True, timeout=self.timeout) as r:
            r.raise_for_status()
            yield from parse_events(r.iter_lines(decode_unicode=True))

    def approve(self, run_id: str, approved: bool, by: str) -> None:
        r = requests.post(f"{self.base}/runs/{run_id}/approve", headers=self.headers,
                          json={"approved": approved, "by": by}, timeout=self.timeout)
        r.raise_for_status()
# [/snip]


def load_token(env=None, path="out/access_token.txt") -> str:
    """API_TOKEN if set, else the file saved by ch34/04_cognito_login.py. Never typed in a page."""
    env = os.environ if env is None else env
    token = env.get("API_TOKEN", "").strip()
    if not token and Path(path).exists():
        token = Path(path).read_text(encoding="utf-8").strip()
    return token


def friendly_error(exc: Exception) -> str:
    """One plain sentence for the person; the detail goes to the log, not the screen."""
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        code = exc.response.status_code
        return {401: "Your sign-in has expired or is wrong. Sign in again and reload.",
                404: "That run no longer exists.",
                400: "The server did not accept that request."}.get(code, f"Server error ({code}).")
    if isinstance(exc, requests.ConnectionError):
        return "Cannot reach the server. Is it running, and is the address right?"
    if isinstance(exc, requests.Timeout):
        return "The server took too long to answer."
    return "Something unexpected happened."
