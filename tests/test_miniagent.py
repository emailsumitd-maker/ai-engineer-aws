import json

from aie.miniagent import END, call, new_state, route, run, say, scripted


def tools():
    return {"kev": lambda cve_id: {"cve_id": cve_id, "in_kev": True, "date_added": "2099-01-05"}}


def test_two_model_calls_one_tool_call():
    model = scripted(call("kev", cve_id="CVE-2099-0001"), say("Urgent. [kev]"))
    state = run("Patch CVE-2099-0001?", model, tools())
    roles = [m["role"] for m in state["messages"]]
    assert roles == ["system", "user", "assistant", "tool", "assistant"]
    assert state["steps"] == 2
    assert json.loads(state["messages"][3]["content"])["date_added"] == "2099-01-05"


def test_no_tool_means_one_step():
    state = run("hi", scripted(say("hello")), tools())
    assert state["steps"] == 1 and state["messages"][-1]["content"] == "hello"


def test_tool_error_is_shown_to_model_not_raised():
    model = scripted(call("kev"), say("sorry"))             # missing argument
    state = run("q", model, tools())
    assert "TypeError" in state["messages"][3]["content"]


def test_unknown_tool_is_an_error_message():
    state = run("q", scripted(call("nope", x=1), say("ok")), tools())
    assert "KeyError" in state["messages"][3]["content"]


def test_step_limit_ends_a_loop():
    forever = lambda messages: call("kev", cve_id="CVE-2099-0001")  # noqa: E731
    state = run("q", forever, tools(), max_steps=3)
    assert state["steps"] == 3
    assert route(state, 3) == END


def test_state_is_not_mutated_in_place():
    s = new_state("q")
    before = list(s["messages"])
    run("q", scripted(say("x")), tools())
    assert s["messages"] == before
