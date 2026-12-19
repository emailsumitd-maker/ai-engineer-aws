from aie import brief_graph as bgf
from aie import multiagent as ma
from aie import triage_graph as tg
from aie.minigraph import END, START, MiniGraph
from aie.ragkit import build

_, VEC, KW = build()


def test_specialists_return_small_summaries():
    meter = ma.Meter()
    intel = ma.intel_specialist("CVE-2099-0001", meter)
    assert intel["in_kev"] is True and intel["cwes"] == ["CWE-94"]
    hunt = ma.hunt_specialist("CVE-2099-0001", intel, meter, VEC, KW)
    assert 1 <= len(hunt["leads"]) <= 3 and all("note" in x for x in hunt["leads"])
    assert meter.reads["hunt"] > meter.reads.get("supervisor", 0)


# [snip:meter]
def test_subagents_shrink_the_supervisor_context_but_not_the_total():
    ids = ["CVE-2099-0001", "CVE-2099-0002", "CVE-2099-0003"]
    solo, split = ma.Meter(), ma.Meter()
    for c in ids:
        ma.supervisor_brief(c, solo, VEC, KW, subagents=False)
        ma.supervisor_brief(c, split, VEC, KW, subagents=True)
    assert split.reads["supervisor"] < solo.reads["supervisor"] / 2
    assert sum(split.reads.values()) > solo.reads["supervisor"]
# [/snip]


def test_briefing_priority_follows_policy():
    b = ma.supervisor_brief("CVE-2099-0003", ma.Meter(), VEC, KW)
    assert b["priority"] == "low" and b["intel"]["in_kev"] is False


def test_brief_graph_runs_end_to_end_with_a_subgraph(tmp_path):
    triage = tg.wire(MiniGraph(tg.TriageState), START, END, tg.rule_drafter,
                     ticket_path=tmp_path / "t.jsonl").compile()
    meter = ma.Meter()
    graph = bgf.wire_brief(MiniGraph(bgf.BriefState), START, END, meter, VEC, KW,
                           triage).compile()
    out = graph.invoke({"cve_id": "CVE-2099-0001"})
    assert out["triage"] == {"status": "ticketed", "priority": "urgent", "ticket": "SEC-0001"}
    assert out["briefing"].startswith("CVE-2099-0001: urgent priority")
    assert "log" not in out["triage"]            # only three fields were copied back
    assert set(meter.reads) == {"intel", "hunt"}
