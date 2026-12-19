from operator import add
from typing import Annotated, TypedDict

import pytest

from aie import triage_graph as tg
from aie.minigraph import END, START, MiniGraph, StepLimitError, reducers_from


def build(drafter, tmp_path):
    g = MiniGraph(tg.TriageState)
    tg.wire(g, START, END, drafter, ticket_path=tmp_path / "t.jsonl")
    return g.compile()


def test_reducers_are_read_from_the_state_schema():
    class S(TypedDict):
        a: int
        b: Annotated[list, add]
    assert list(reducers_from(S)) == ["b"]


def test_reducer_appends_and_plain_keys_overwrite():
    g = MiniGraph(tg.TriageState)
    merged = g._merge({"log": ["a"], "status": "x"}, {"log": ["b"], "status": "y"})
    assert merged == {"log": ["a", "b"], "status": "y"}


def test_good_drafter_goes_straight_to_a_ticket(tmp_path):
    out = build(tg.rule_drafter, tmp_path).invoke({"cve_id": "CVE-2099-0001"})
    assert out["status"] == "ticketed" and out["ticket"]["priority"] == "urgent"
    assert out["drafts"] == 1 and out["problems"] == []


def test_flawed_first_draft_is_repaired_after_feedback(tmp_path):
    trace = []
    graph = build(tg.flawed_then_fixed_drafter, tmp_path)
    out = graph.invoke({"cve_id": "CVE-2099-0001"}, trace=trace)
    assert out["drafts"] == 2 and out["status"] == "ticketed"
    names = [name for name, _ in trace]
    assert names == ["gather", "draft", "check", "draft", "check", "finalize"]


# [snip:never]
def test_a_drafter_that_never_improves_is_escalated_not_looped_forever(tmp_path):
    out = build(tg.always_wrong_drafter, tmp_path).invoke({"cve_id": "CVE-2099-0002"})
    assert out["status"] == "escalated" and out["drafts"] == tg.MAX_DRAFTS
    assert out.get("ticket") is None and not (tmp_path / "t.jsonl").exists()
# [/snip]


def test_step_limit_stops_a_runaway_graph():
    g = MiniGraph(tg.TriageState)
    g.add_node("spin", lambda s: {})
    g.add_edge(START, "spin")
    g.add_edge("spin", "spin")
    with pytest.raises(StepLimitError):
        g.invoke({}, max_steps=5)


def test_invalid_decision_shape_becomes_a_problem_not_a_crash():
    out = tg.check({"decision": {"cve_id": "bad"}, "evidence": {}})
    assert out["problems"][0].startswith("invalid decision")


def test_router_logic_alone():
    assert tg.route_after_check({"problems": []}) == "finalize"
    assert tg.route_after_check({"problems": ["x"], "drafts": 1}) == "draft"
    assert tg.route_after_check({"problems": ["x"], "drafts": tg.MAX_DRAFTS}) == "escalate"
