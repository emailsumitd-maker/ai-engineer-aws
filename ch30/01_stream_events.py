"""See exactly what a browser would receive for one approval run. Runs offline."""
from aie import config
from aie.runs import OfflineRunner
from aie.sse import format_sse

path = config.OUT_DIR / "ch30_tickets.jsonl"
path.unlink(missing_ok=True)
runner = OfflineRunner(path)


# [snip:replay]
def show(run_id: str, after: int = 0) -> int:
    for event_id, name, data in runner.events(run_id, after):
        print(format_sse(event_id, name, data), end="")
        after = event_id
    return after


run_id = runner.start("CVE-2099-0001")
print("--- stream 1 (the run pauses and the stream ends) ---")
last = show(run_id)
print("status:", runner.status(run_id)["status"])
# [/snip]

runner.resume(run_id, approved=True, by="dana")
print(f"\n--- stream 2 (reconnect with Last-Event-ID: {last}) ---")
show(run_id, after=last)
print("status:", runner.status(run_id)["status"])
