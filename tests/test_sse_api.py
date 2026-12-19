import json

import pytest

from aie.api import build_app
from aie.runs import OfflineRunner
from aie.sse import chunk_to_event, format_sse, parse_sse

from asgi_client import call, run

TOKEN = "test-token-0123456789"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture
def app(tmp_path):
    return build_app(OfflineRunner(tmp_path / "t.jsonl"), TOKEN)


def post(app, path, body, headers=AUTH):
    return run(call(app, "POST", path, body, headers))


def get(app, path, headers=AUTH):
    return run(call(app, "GET", path, b"", headers))


def stream(app, run_id, last_id=0):
    headers = dict(AUTH, **({"Last-Event-ID": str(last_id)} if last_id else {}))
    status, hdrs, body = get(app, f"/runs/{run_id}/events", headers)
    assert status == 200 and hdrs["content-type"].startswith("text/event-stream")
    return parse_sse(body.decode())


def test_health_needs_no_token_but_other_routes_do(app):
    assert get(app, "/health", {})[0] == 200
    assert post(app, "/runs", {"cve_id": "CVE-2099-0001"}, {})[0] == 401
    wrong = {"Authorization": "Bearer nope"}
    assert post(app, "/runs", {"cve_id": "CVE-2099-0001"}, wrong)[0] == 401


def test_urgent_run_streams_steps_then_pauses_with_a_question(app):
    status, _, body = post(app, "/runs", {"cve_id": "CVE-2099-0001"})
    run_id = json.loads(body)["run_id"]
    assert status == 201
    events = stream(app, run_id)
    names = [e["event"] for e in events]
    assert names == ["step", "step", "step", "interrupt", "done"]
    assert [e["id"] for e in events] == [1, 2, 3, 4, 5]
    assert events[3]["data"]["question"].startswith("Open a urgent ticket")
    assert json.loads(get(app, f"/runs/{run_id}")[2])["status"] == "waiting"


# [snip:reconnect]
def test_approve_then_reconnect_with_last_event_id_gets_only_new_events(app):
    run_id = json.loads(post(app, "/runs", {"cve_id": "CVE-2099-0002"})[2])["run_id"]
    first = stream(app, run_id)
    status, _, _ = post(app, f"/runs/{run_id}/approve", {"approved": True, "by": "dana"})
    assert status == 202
    later = stream(app, run_id, last_id=first[-1]["id"])
    assert [e["event"] for e in later] == ["step", "step", "result", "done"]
    assert later[0]["id"] == first[-1]["id"] + 1
    assert later[-2]["data"]["status"] == "ticketed" and later[-2]["data"]["ticket"]
# [/snip]


def test_rejection_ends_without_a_ticket(app):
    run_id = json.loads(post(app, "/runs", {"cve_id": "CVE-2099-0001"})[2])["run_id"]
    post(app, f"/runs/{run_id}/approve", {"approved": False, "by": "lee"})
    result = [e for e in stream(app, run_id) if e["event"] == "result"][0]
    assert result["data"] == {"status": "rejected", "ticket": None}


def test_low_priority_run_does_not_pause(app):
    run_id = json.loads(post(app, "/runs", {"cve_id": "CVE-2099-0003"})[2])["run_id"]
    names = [e["event"] for e in stream(app, run_id)]
    assert names[-2:] == ["result", "done"] and "interrupt" not in names


@pytest.mark.parametrize("body", [{"cve_id": "nonsense"}, {}, {"cve_id": "CVE-1-1"}])
def test_bad_cve_ids_are_rejected(app, body):
    assert post(app, "/runs", body)[0] == 400


def test_bad_bodies_are_rejected(app):
    assert post(app, "/runs", b"not json")[0] == 400
    assert post(app, "/runs", b'["a list"]')[0] == 400
    assert post(app, "/runs", b'{"cve_id": "' + b"x" * 5000 + b'"}')[0] == 400


def test_unknown_run_and_wrong_state(app):
    assert get(app, "/runs/run-9999")[0] == 404
    assert post(app, "/runs/run-9999/approve", {"approved": True})[0] == 404
    run_id = json.loads(post(app, "/runs", {"cve_id": "CVE-2099-0003"})[2])["run_id"]
    assert post(app, f"/runs/{run_id}/approve", {"approved": True})[0] == 400   # not waiting
    waiting = json.loads(post(app, "/runs", {"cve_id": "CVE-2099-0001"})[2])["run_id"]
    assert post(app, f"/runs/{waiting}/approve", {"approved": "yes"})[0] == 400


def test_cors_allows_only_the_listed_origin(app):
    ask = {"Origin": "http://localhost:8501", "Access-Control-Request-Method": "POST"}
    status, headers, _ = run(call(app, "OPTIONS", "/runs", b"", ask))
    assert status == 200 and headers["access-control-allow-origin"] == "http://localhost:8501"
    ask["Origin"] = "http://evil.example"
    _, headers, _ = run(call(app, "OPTIONS", "/runs", b"", ask))
    assert "access-control-allow-origin" not in headers


def test_short_token_is_refused(tmp_path):
    with pytest.raises(ValueError):
        build_app(OfflineRunner(tmp_path / "t.jsonl"), "short")


def test_sse_format_round_trips_and_rejects_unknown_events():
    text = format_sse(7, "step", {"node": "check", "note": "line\nbreak"})
    assert text.count("\n") == 4 and text.endswith("\n\n")
    assert parse_sse(text) == [{"id": 7, "event": "step",
                                "data": {"node": "check", "note": "line\nbreak"}}]
    with pytest.raises(ValueError):
        format_sse(1, "mystery", {})


class Interrupt:
    def __init__(self, value):
        self.value = value


class Piece:
    def __init__(self, content):
        self.content = content


def test_langgraph_chunks_translate_to_our_events():
    assert chunk_to_event({"type": "updates", "ns": (), "data": {"check": {"log": ["a", "b"]}}}) \
        == ("step", {"node": "check", "note": "b"})
    got = chunk_to_event({"type": "updates", "ns": (),
                          "data": {"__interrupt__": (Interrupt({"question": "ok?"}),)}})
    assert got == ("interrupt", {"question": "ok?"})
    assert chunk_to_event({"type": "messages", "ns": (), "data": (Piece("Pat"), {})}) \
        == ("token", {"text": "Pat"})
    assert chunk_to_event({"type": "messages", "ns": (), "data": (Piece(""), {})}) is None
    assert chunk_to_event({"type": "custom", "ns": (), "data": "50%"}) == ("progress",
                                                                          {"message": "50%"})
    assert chunk_to_event({"type": "debug", "ns": (), "data": {}}) is None


class SlowRunner:
    """Pretends a run is still going for a few polls, then finishes."""

    def __init__(self):
        self.polls = 0
        self.all = [(1, "step", {"node": "a", "note": ""}), (2, "token", {"text": "Hi"}),
                    (3, "result", {"status": "ticketed", "ticket": "SEC-1"}), (4, "done", {})]

    def status(self, run_id):
        self.polls += 1
        return {"status": "running" if self.polls < 5 else "done"}

    def events(self, run_id, after=0):
        visible = min(len(self.all), self.polls)          # events appear one per poll
        return [e for e in self.all[:visible] if e[0] > after]


def test_stream_stays_open_while_the_run_is_running_and_sends_everything():
    app = build_app(SlowRunner(), TOKEN)
    _, _, body = get(app, "/runs/run-1/events")
    assert [e["event"] for e in parse_sse(body.decode())] == ["step", "token", "result", "done"]
