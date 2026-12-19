"""Read the history of a run, replay from an old checkpoint, let a human edit. Runs offline."""
from aie import config
from aie.approval_graph import ApprovalState, wire_approval
from aie.minicheckpoint import END, START, CheckpointGraph, Saver, interrupt
from aie.triage_graph import flawed_then_fixed_drafter

work = config.OUT_DIR / "ch21b"
work.mkdir(exist_ok=True)
for f in work.glob("*"):
    f.unlink()

graph = wire_approval(CheckpointGraph(ApprovalState, Saver()), START, END,
                      flawed_then_fixed_drafter, interrupt,
                      ticket_path=work / "tickets.jsonl").compile()
graph.run("t", {"cve_id": "CVE-2099-0001"})

# [snip:history]
print("history, newest first:")
for cp in graph.get_state_history("t"):
    state = cp["state"]
    priority = (state.get("decision") or {}).get("priority", "-")
    print(f"  {cp['id']}  after {cp['source']:<12} next={cp['next']:<9} "
          f"drafts={state.get('drafts', '-')} priority={priority}")
# [/snip]

# [snip:replay]
first_check = [c for c in graph.get_state_history("t") if c["next"] == "check"][-1]
print("\nreplay from", first_check["id"], "(the flawed first draft, before the check):")
out = graph.run("t", checkpoint_id=first_check["id"])
print("  nodes after that point ran again; drafts =", out["drafts"], "| paused:",
      "__interrupt__" in out)
# [/snip]

print("\na human edits the summary while the run is paused:")
# [snip:edit]
decision = dict(graph.get_state("t")["state"]["decision"], summary="Edited: patch in 24 hours")
graph.update_state("t", {"decision": decision})
out = graph.run("t", resume={"approved": True, "by": "dana"})
print("  ticket note:", out["ticket"]["note"])
# [/snip]
print("  checkpoints kept:", len(graph.get_state_history("t")))
