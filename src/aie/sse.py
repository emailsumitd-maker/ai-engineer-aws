"""Server-Sent Events helpers and the translation from LangGraph stream chunks to our events.

Our event vocabulary (what a web page receives):
  step       a graph node finished            {"node": "check", "note": "check: 0 problem(s)"}
  token      a piece of model text            {"text": "Patch"}
  progress   a custom progress message        {"message": "..."}
  interrupt  the run is waiting for a person  {"question": "...", ...}
  result     the final answer                 {"status": "ticketed", "ticket": "SEC-0001"}
  error      something failed                 {"message": "..."}
  done       the stream is finished (always the last event)
"""
import json
from typing import Optional

EVENT_TYPES = ("step", "token", "progress", "interrupt", "result", "error", "done")


# [snip:format]
def format_sse(event_id: int, event: str, data: dict) -> str:
    """One SSE message. JSON never contains a raw newline, so one data: line is enough."""
    if event not in EVENT_TYPES:
        raise ValueError(f"unknown event type {event!r}")
    return f"id: {event_id}\nevent: {event}\ndata: {json.dumps(data, separators=(',', ':'))}\n\n"
# [/snip]


def parse_sse(text: str) -> list:
    """Parse SSE text back into [{'id', 'event', 'data'}]. For tests and Python clients."""
    out = []
    for block in text.split("\n\n"):
        if not block.strip() or block.startswith(":"):          # blank or a comment/ping
            continue
        msg = {}
        for line in block.splitlines():
            key, _, value = line.partition(": ")
            msg[key] = value
        out.append({"id": int(msg["id"]), "event": msg["event"], "data": json.loads(msg["data"])})
    return out


# [snip:translate]
def chunk_to_event(chunk: dict) -> Optional[tuple]:
    """Translate one LangGraph v2 stream chunk {"type", "ns", "data"} to (event, data) or None.

    Written from the LangGraph streaming documentation (v2 chunks, LangGraph 1.1 or newer).
    Unknown chunks are ignored.
    """
    kind, data = chunk.get("type"), chunk.get("data")
    if kind == "updates" and isinstance(data, dict):
        if "__interrupt__" in data:
            first = list(data["__interrupt__"])[0]
            value = getattr(first, "value", first)
            return "interrupt", value if isinstance(value, dict) else {"question": str(value)}
        node = next(iter(data), None)
        update = data.get(node) or {}
        note = (update.get("log") or [""])[-1] if isinstance(update, dict) else ""
        return "step", {"node": node, "note": note}
    if kind == "messages":
        message, _meta = data
        text = getattr(message, "content", "")
        if isinstance(text, str) and text:
            return "token", {"text": text}
        return None
# [/snip]
    if kind == "custom":
        return "progress", {"message": str(data)[:200]}
    return None
