import json

import pytest

from aie import approval_graph as ag
from aie import triage_graph as tg
from aie.minicheckpoint import END, START, CheckpointGraph, Saver, interrupt


def build(tmp_path, drafter=tg.rule_drafter, saver=None):
    saver = saver or Saver(tmp_path / "cp.json")
    graph = ag.wire_approval(CheckpointGraph(ag.ApprovalState, saver), START, END, drafter,
                             interrupt, ticket_path=tmp_path / "t.jsonl").compile()
    return graph, saver


def tickets(tmp_path):
    p = tmp_path / "t.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def test_urgent_cve_pauses_and_creates_no_ticket_yet(tmp_path):
    graph, _ = build(tmp_path)
    out = graph.run("t1", {"cve_id": "CVE-2099-0001"})
    assert out["__interrupt__"][0]["question"].startswith("Open a urgent ticket")
    assert tickets(tmp_path) == [] and graph.get_state("t1")["next"] == "approve"


# [snip:once]
def test_resume_with_approval_opens_exactly_one_ticket(tmp_path):
    graph, _ = build(tmp_path)
    graph.run("t1", {"cve_id": "CVE-2099-0001"})
    out = graph.run("t1", resume={"approved": True, "by": "dana"})
    assert out["status"] == "ticketed" and out["approver"] == "dana"
    assert len(tickets(tmp_path)) == 1
# [/snip]


def test_rejection_creates_no_ticket(tmp_path):
    graph, _ = build(tmp_path)
    graph.run("t1", {"cve_id": "CVE-2099-0001"})
    out = graph.run("t1", resume={"approved": False, "by": "dana"})
    assert out["status"] == "rejected" and tickets(tmp_path) == []


def test_low_priority_does_not_pause(tmp_path):
    graph, _ = build(tmp_path)
    out = graph.run("t1", {"cve_id": "CVE-2099-0003"})
    assert out["status"] == "ticketed" and "__interrupt__" not in out


# [snip:restart]
def test_pause_survives_a_restart(tmp_path):
    graph, _ = build(tmp_path)
    graph.run("t1", {"cve_id": "CVE-2099-0002"})
    graph2, _ = build(tmp_path, saver=Saver(tmp_path / "cp.json"))     # a "new process"
    out = graph2.run("t1", resume={"approved": True, "by": "lee"})
    assert out["status"] == "ticketed"
# [/snip]


def test_finalize_is_safe_to_run_twice(tmp_path):
    graph, _ = build(tmp_path)
    graph.run("t1", {"cve_id": "CVE-2099-0001"})
    graph.run("t1", resume={"approved": True, "by": "dana"})
    cp = [c for c in graph.get_state_history("t1") if c["next"] == "finalize"][0]
    again = graph.run("t1", checkpoint_id=cp["id"])                    # replay the last step
    assert again["ticket"]["ticket"] == tickets(tmp_path)[0]["ticket"]
    assert len(tickets(tmp_path)) == 1


def test_history_is_newest_first_and_update_state_forks(tmp_path):
    graph, _ = build(tmp_path)
    graph.run("t1", {"cve_id": "CVE-2099-0001"})
    history = graph.get_state_history("t1")
    assert history[0]["next"] == "approve" and history[-1]["source"] == "input"
    new = graph.update_state("t1", {"log": ["a human note"]})
    assert new["source"] == "update_state" and new["state"]["log"][-1] == "a human note"
    assert len(graph.get_state_history("t1")) == len(history) + 1


def test_replay_from_an_old_checkpoint_reruns_later_nodes(tmp_path):
    graph, _ = build(tmp_path, drafter=tg.flawed_then_fixed_drafter)
    graph.run("t1", {"cve_id": "CVE-2099-0001"})
    before_check = [c for c in graph.get_state_history("t1") if c["next"] == "check"][-1]
    assert before_check["state"]["decision"]["priority"] == "low"       # the flawed first draft
    out = graph.run("t1", checkpoint_id=before_check["id"])
    assert out["__interrupt__"] and out["drafts"] == 2                   # repaired draft, paused


def test_human_edit_through_update_state(tmp_path):
    graph, _ = build(tmp_path)
    graph.run("t1", {"cve_id": "CVE-2099-0001"})
    d = dict(graph.get_state("t1")["state"]["decision"], summary="edited by dana")
    graph.update_state("t1", {"decision": d})
    out = graph.run("t1", resume={"approved": True, "by": "dana"})
    assert out["ticket"]["note"] == "edited by dana"


def test_unknown_thread_raises(tmp_path):
    graph, _ = build(tmp_path)
    with pytest.raises(KeyError):
        graph.run("nope")
