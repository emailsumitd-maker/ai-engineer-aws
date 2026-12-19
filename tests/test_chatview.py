import threading
import time

import pytest
import requests
import uvicorn

from aie import config
from aie.api import build_app
from aie.chatview import Api, Chat, friendly_error, load_token, parse_events, safe_text
from aie.runs import OfflineRunner

TOKEN = "t" * 24


def test_parse_events_handles_split_chunks_and_bytes():
    lines = [b"id: 1", b"event: step", b'data: {"node":"gather"}', b"", b"id: 2",
             b"event: done", b"data: {}", b""]
    assert list(parse_events(lines)) == [(1, "step", {"node": "gather"}), (2, "done", {})]


def test_safe_text_removes_images_and_defuses_links():
    out = safe_text("see ![x](https://evil.test/a?d=SECRET) and [docs](https://ok.test/p) "
                    "or https://bare.test/x")
    assert "![" not in out and "https://evil" not in out
    assert "docs (https:// ok.test/p)" in out and "https://bare" not in out
    assert safe_text("plain words") == "plain words"


def test_chat_follows_a_run_to_a_question_and_an_answer():
    chat = Chat()
    chat.start("run-1", "CVE-2099-0001")
    chat.apply(1, "step", {"node": "gather", "note": "gather: 3 facts"})
    chat.apply(2, "interrupt", {"question": "Approve ticket?"})
    assert chat.status == "waiting" and chat.question == "Approve ticket?"
    chat.apply(3, "done", {})
    assert chat.status == "waiting"                      # done does not cancel the question
    chat.status = "running"
    chat.apply(4, "result", {"status": "ticketed", "ticket": "SEC-0001"})
    chat.apply(5, "done", {})
    assert chat.status == "done" and chat.last_id == 5 and chat.question == ""
    assert chat.shown()[-1]["text"] == "status: ticketed; ticket: SEC-0001"


def test_tokens_join_into_one_message_and_errors_fail_the_run():
    chat = Chat()
    chat.start("r", "CVE-2099-0001")
    for i, t in enumerate(["Pat", "ch ", "now"], 1):
        chat.apply(i, "token", {"text": t})
    assert [m["text"] for m in chat.shown() if m["role"] == "assistant"] == ["Patch now"]
    chat.apply(4, "error", {"message": "boom ![x](http://e/y)"})
    chat.apply(5, "done", {})
    assert chat.status == "failed" and "![" not in chat.shown()[-1]["text"]


def test_an_image_address_split_across_chunks_is_still_removed():
    chat = Chat()
    chat.start("r", "CVE-2099-0001")
    for i, t in enumerate(["ok ![a", "](https://ev", "il.test/?d=SECRET)", " done"], 1):
        chat.apply(i, "token", {"text": t})
    # the address is complete only after the third piece; the joined text is cleaned each time
    final = chat.shown()[-1]["text"]
    assert final == "ok [image removed] done"


def test_load_token_prefers_environment_then_file(tmp_path):
    f = tmp_path / "t.txt"
    f.write_text("from-file\n")
    assert load_token({"API_TOKEN": " env-token "}, f) == "env-token"
    assert load_token({}, f) == "from-file"
    assert load_token({}, tmp_path / "missing.txt") == ""


def test_friendly_errors_do_not_leak_details():
    resp = requests.Response()
    resp.status_code = 401
    assert "sign-in" in friendly_error(requests.HTTPError(response=resp))
    assert "Cannot reach" in friendly_error(requests.ConnectionError("secret host"))
    assert friendly_error(KeyError("x")) == "Something unexpected happened."


@pytest.fixture()
def server(tmp_path):
    app = build_app(OfflineRunner(tmp_path / "t.jsonl"), TOKEN)
    cfg = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error")
    srv = uvicorn.Server(cfg)
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()
    for _ in range(100):
        if srv.started:
            break
        time.sleep(0.05)
    port = srv.servers[0].sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}"
    srv.should_exit = True
    thread.join(timeout=5)


def test_page_logic_against_the_real_server(server):
    api = Api(server, TOKEN)
    chat = Chat()
    chat.start(api.start("CVE-2099-0001"), "CVE-2099-0001")
    for event in api.events(chat.run_id, chat.last_id):
        chat.apply(*event)
    assert chat.status == "waiting" and chat.question and chat.steps
    api.approve(chat.run_id, True, "dana")
    chat.status = "running"
    for event in api.events(chat.run_id, chat.last_id):      # only the new events arrive
        chat.apply(*event)
    assert chat.status == "done" and "ticket" in chat.shown()[-1]["text"]


def test_wrong_token_is_a_friendly_sign_in_message(server):
    with pytest.raises(requests.HTTPError) as err:
        Api(server, "wrong-token-wrong-token").start("CVE-2099-0001")
    assert "sign-in" in friendly_error(err.value)
