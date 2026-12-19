from aie.agentcore_handler import MAX_PROMPT_CHARS, make_invoke


def fake_agent(prompt, session_id):
    return f"[{session_id}] {prompt}"


def test_good_payload_returns_answer_and_session():
    out = make_invoke(fake_agent)({"prompt": " hello ", "session_id": "s1"})
    assert out == {"answer": "[s1] hello", "session_id": "s1"}


def test_missing_or_wrong_payloads_are_bad_requests():
    invoke = make_invoke(fake_agent)
    for bad in [{}, {"prompt": ""}, {"prompt": 5}, "text", None, {"prompt": "   "}]:
        assert invoke(bad)["error"] == "bad_request"


def test_very_long_prompt_is_refused():
    out = make_invoke(fake_agent)({"prompt": "x" * (MAX_PROMPT_CHARS + 1)})
    assert out["error"] == "bad_request"


def test_agent_exception_becomes_a_stable_error_without_details():
    def boom(prompt, session_id):
        raise RuntimeError("secret internal detail")

    out = make_invoke(boom)({"prompt": "hi"})
    assert out == {"error": "agent_failed", "message": "RuntimeError"}


def test_default_session_id():
    assert make_invoke(fake_agent)({"prompt": "hi"})["session_id"] == "default"
