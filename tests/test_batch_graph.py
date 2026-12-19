from aie import batch_graph as bg
from aie import triage_graph as tg
from aie.minigraph import END, START, MiniGraph, Send


def make(tmp_path, drafter=tg.rule_drafter):
    triage = tg.wire(MiniGraph(tg.TriageState), START, END, drafter,
                     ticket_path=tmp_path / "t.jsonl").compile()
    return bg.wire_batch(MiniGraph(bg.BatchState), START, END, Send, triage).compile()


def test_plan_validates_dedupes_and_caps():
    items = ["cve-2099-0001", "CVE-2099-0001", "nonsense", " CVE-2099-0002 "]
    out = bg.plan({"cve_ids": items})
    assert out["cve_ids"] == ["CVE-2099-0001", "CVE-2099-0002"]
    assert out["rejected"] == [{"item": "nonsense", "why": "not a CVE id"}]
    many = [f"CVE-2099-{i:04d}" for i in range(1, 40)]
    capped = bg.plan({"cve_ids": many})
    assert len(capped["cve_ids"]) == bg.MAX_BATCH and len(capped["rejected"]) == 39 - bg.MAX_BATCH


def test_whole_batch_runs_and_is_ranked_urgent_first(tmp_path):
    ids = ["CVE-2099-0004", "CVE-2099-0002", "CVE-2099-0003", "CVE-2099-0001", "oops"]
    out = make(tmp_path).invoke({"cve_ids": ids})
    ranked = out["report"]["ranked"]
    assert [r[1] for r in ranked] == ["urgent", "urgent", "low", "low"]
    assert [r[0] for r in ranked[:2]] == ["CVE-2099-0001", "CVE-2099-0002"]
    assert out["report"]["status_counts"] == {"ticketed": 4}
    assert out["report"]["rejected"][0]["item"] == "oops"
    assert len(out["results"]) == 4 and out["report"]["total_drafts"] == 4


# [snip:failing]
def test_a_failing_item_is_reported_and_does_not_stop_the_others(tmp_path):
    def picky(evidence, problems):
        d = tg.always_wrong_drafter(evidence, problems)
        return d if evidence["cve_id"] == "CVE-2099-0001" else tg.rule_drafter(evidence, problems)
    out = make(tmp_path, picky).invoke({"cve_ids": ["CVE-2099-0001", "CVE-2099-0003"]})
    assert out["report"]["needs_human"] == ["CVE-2099-0001"]
    assert out["report"]["status_counts"] == {"ticketed": 1, "escalated": 1}
# [/snip]


def test_empty_or_all_invalid_batch_produces_an_empty_report(tmp_path):
    out = make(tmp_path).invoke({"cve_ids": ["nope", "also nope"]})
    assert out["report"]["ranked"] == [] and len(out["report"]["rejected"]) == 2
    assert out["report"]["total_drafts"] == 0
