"""Triage a batch with fan-out and a summary report. Runs offline."""
from aie import config
from aie.batch_graph import BatchState, wire_batch
from aie.minigraph import END, START, MiniGraph, Send
from aie.triage_graph import TriageState, flawed_then_fixed_drafter, wire

tickets = config.OUT_DIR / "ch20_tickets.jsonl"
tickets.unlink(missing_ok=True)

# [snip:run]
triage = wire(MiniGraph(TriageState), START, END, flawed_then_fixed_drafter,
              ticket_path=tickets).compile()
batch = wire_batch(MiniGraph(BatchState), START, END, Send, triage).compile()

ids = ["CVE-2099-0003", "CVE-2099-0001", "CVE-2099-0004", "CVE-2099-0002", "not-a-cve",
       "cve-2099-0001"]
report = batch.invoke({"cve_ids": ids})["report"]
for cve, priority, ticket in report["ranked"]:
    print(f"{cve}  {priority:<7} {ticket}")
print("status counts:", report["status_counts"])
print("needs a human:", report["needs_human"])
print("total drafts :", report["total_drafts"], "(more than 1 per CVE = a repaired draft)")
print("rejected     :", report["rejected"])
# [/snip]
