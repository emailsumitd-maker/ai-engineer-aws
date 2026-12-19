"""Pause for a human, survive a restart, resume, reject, and never double-file. Runs offline."""
import json

from aie import config
from aie.approval_graph import ApprovalState, wire_approval
from aie.minicheckpoint import END, START, CheckpointGraph, Saver, interrupt
from aie.triage_graph import rule_drafter

work = config.OUT_DIR / "ch21"
work.mkdir(exist_ok=True)
for f in work.glob("*"):
    f.unlink()
tickets, store = work / "tickets.jsonl", work / "checkpoints.json"


def make_graph():
    """Build a fresh graph and load saved checkpoints from disk: like starting a new process."""
    saver = Saver(store)
    graph = wire_approval(CheckpointGraph(ApprovalState, saver), START, END, rule_drafter,
                          interrupt, ticket_path=tickets)
    return graph.compile()


def count_tickets() -> int:
    return len(tickets.read_text().splitlines()) if tickets.exists() else 0


# [snip:demo]
graph = make_graph()
out = graph.run("alice-1", {"cve_id": "CVE-2099-0001"})
print("1. paused ->", json.dumps(out["__interrupt__"][0]["question"]))
print("   tickets so far:", count_tickets(), "| next node:", graph.get_state("alice-1")["next"])
# [/snip]

graph = make_graph()                       # "the server restarted": new objects, same file
out = graph.run("alice-1", resume={"approved": True, "by": "dana"})
print("2. resumed after restart ->", out["status"], out["ticket"]["ticket"], "by",
      out["approver"])

out = make_graph().run("bob-1", {"cve_id": "CVE-2099-0002"})
out = make_graph().run("bob-1", resume={"approved": False, "by": "lee"})
print("3. rejected ->", out["status"], "| tickets:", count_tickets())

out = make_graph().run("carol-1", {"cve_id": "CVE-2099-0003"})
print("4. low priority ->", out["status"], "without pausing | tickets:", count_tickets())

# [snip:replay]
g = make_graph()
last = [c for c in g.get_state_history("alice-1") if c["next"] == "finalize"][0]
again = g.run("alice-1", checkpoint_id=last["id"])
print("5. replayed finalize ->", again["log"][-1], "| tickets:", count_tickets())
# [/snip]
