import json

from aie.minimcp import MiniServer, notification, request

SCHEMA = {"type": "object", "properties": {"n": {"type": "integer"}}}


def double(n):
    if n < 0:
        raise ValueError("n must not be negative")
    return {"n": n * 2}


def make():
    return MiniServer("t", {"double": ("Double a number.", SCHEMA, double)})


def start(server):
    server.handle(request(1, "initialize", {}))
    assert server.handle(notification("notifications/initialized")) is None


def test_nothing_works_before_the_handshake():
    reply = json.loads(make().handle(request(1, "tools/list")))
    assert reply["error"]["code"] == -32002


def test_list_and_call_after_handshake():
    s = make()
    start(s)
    tools = json.loads(s.handle(request(2, "tools/list")))["result"]["tools"]
    assert tools[0]["name"] == "double" and "inputSchema" in tools[0]
    out = json.loads(s.handle(request(3, "tools/call", {"name": "double", "arguments": {"n": 4}})))
    assert json.loads(out["result"]["content"][0]["text"]) == {"n": 8}
    assert out["result"]["isError"] is False


def test_a_tool_problem_is_a_result_the_model_can_read_not_a_protocol_error():
    s = make()
    start(s)
    out = json.loads(s.handle(request(4, "tools/call", {"name": "double", "arguments": {"n": -1}})))
    assert "error" not in out and out["result"]["isError"] is True


def test_unknown_tool_and_method_are_protocol_errors():
    s = make()
    start(s)
    assert "error" in json.loads(s.handle(request(5, "tools/call", {"name": "nope"})))
    assert json.loads(s.handle(request(6, "bogus/method")))["error"]["code"] == -32601
