"""Offline tests for llm, structured and toolloop, using a scripted fake runtime."""
import pytest

from aie import llm
from aie.cve_tools import CVE_TOOLS
from aie.fake import FakeRuntime, text_reply, tool_reply
from aie.guard import BUDGET, BudgetExceeded
from aie.schemas import TriageNote
from aie.structured import StructuredError, extract
from aie.toolloop import run_agent, run_tool

GOOD = {"cve_id": "CVE-2099-0001", "attack_vector": "network", "needs_login": "no",
        "impact": ["code_execution"], "one_line": "Remote code injection."}


@pytest.fixture(autouse=True)
def fresh_budget():
    BUDGET.calls = BUDGET.input_tokens = BUDGET.output_tokens = 0
    BUDGET.max_calls = 40


def test_converse_counts_tokens_and_builds_request():
    rt = FakeRuntime([text_reply("hi", 11, 7)])
    reply = llm.converse([llm.user("x")], system="be brief", model="m", runtime=rt)
    assert llm.text_of(reply) == "hi"
    assert (BUDGET.calls, BUDGET.input_tokens, BUDGET.output_tokens) == (1, 11, 7)
    sent = rt.requests[0]
    assert sent["modelId"] == "m" and sent["system"] == [{"text": "be brief"}]
    assert sent["inferenceConfig"]["temperature"] == 0.0


# [snip:t_budget]
def test_budget_stops_the_call_before_it_is_made():
    BUDGET.max_calls = 1
    rt = FakeRuntime([text_reply("a"), text_reply("b")])
    llm.converse([llm.user("x")], model="m", runtime=rt)
    with pytest.raises(BudgetExceeded):
        llm.converse([llm.user("x")], model="m", runtime=rt)
    assert len(rt.requests) == 1
# [/snip]


def test_errors_are_explained():
    class Boom:
        def converse(self, **_):
            err = RuntimeError("denied")
            err.response = {"Error": {"Code": "AccessDeniedException", "Message": "nope"}}
            raise err

    with pytest.raises(llm.ModelError, match="bedrock:InvokeModel"):
        llm.converse([llm.user("x")], model="m", runtime=Boom())


def test_extract_repairs_invalid_output_once():
    bad = dict(GOOD, attack_vector="the internet")  # not an allowed value
    rt = FakeRuntime([tool_reply(("record_result", bad)), tool_reply(("record_result", GOOD))])
    note = extract("some text", TriageNote, instruction="extract", model="m", runtime=rt)
    assert note.attack_vector == "network"
    assert len(rt.requests) == 2
    retry_msgs = rt.requests[1]["messages"]
    assert retry_msgs[-1]["content"][0]["toolResult"]["status"] == "error"


def test_extract_gives_up_after_repairs():
    bad = dict(GOOD, cve_id="not-a-cve")
    rt = FakeRuntime([tool_reply(("record_result", bad))] * 3)
    with pytest.raises(StructuredError):
        extract("t", TriageNote, instruction="x", model="m", runtime=rt, repairs=2)


def test_agent_runs_tools_and_returns_all_results_in_one_message():
    rt = FakeRuntime([
        tool_reply(("kev_lookup", {"cve_id": "CVE-2099-0001"}),
                   ("epss_lookup", {"cve_id": "CVE-2099-0001"})),
        text_reply("Exploited (KEV) and likely (EPSS 0.97)."),
    ])
    res = run_agent("q", CVE_TOOLS, model="m", runtime=rt)
    assert res.stopped == "end_turn" and res.steps == 2
    results_msg = rt.requests[1]["messages"][-1]
    assert len(results_msg["content"]) == 2          # both results, one message
    assert all("toolResult" in b for b in results_msg["content"])
    assert [t[1] for t in res.trace] == ["kev_lookup", "epss_lookup"]


def test_bad_arguments_and_unknown_tools_come_back_as_errors_not_crashes():
    status, text = run_tool(CVE_TOOLS[0], "kev_lookup", {"cve_id": "'; DROP TABLE x;--"})
    assert status == "error" and "not a valid CVE ID" in text
    status, text = run_tool(None, "made_up_tool", {})
    assert status == "error" and "No tool named" in text


def test_step_limit_stops_a_looping_model():
    call = tool_reply(("kev_lookup", {"cve_id": "CVE-2099-0001"}))
    rt = FakeRuntime([call] * 10)
    res = run_agent("q", CVE_TOOLS, model="m", runtime=rt, max_steps=3)
    assert res.stopped == "max_steps" and len(rt.requests) == 3
