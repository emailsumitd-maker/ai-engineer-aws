"""Run management for the web API: start a run, read its events, resume after approval.

`Runner` is the interface the API needs. OfflineRunner implements it with the checkpointing
MiniGraph so the whole API can be tested without a model or AWS. A live runner would implement
the same four methods with real LangGraph (see live_runner.py).
"""
import itertools
import re
import threading

from .approval_graph import ApprovalState, wire_approval
from .minicheckpoint import END, START, CheckpointGraph, Saver, interrupt
from .triage_graph import rule_drafter

CVE_ID = re.compile(r"^CVE-\d{4}-\d{4,}$")


class UnknownRun(KeyError):
    pass


class BadRequest(ValueError):
    pass


class OfflineRunner:
    def __init__(self, ticket_path, drafter=rule_drafter, max_runs: int = 100):
        self.saver = Saver()
        self.graph = wire_approval(CheckpointGraph(ApprovalState, self.saver), START, END,
                                   drafter, interrupt, ticket_path=ticket_path).compile()
        self.max_runs = max_runs
        self.runs: dict = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()

    # --- the four methods the API uses -------------------------------------------------
    def start(self, cve_id: str) -> str:
        if not CVE_ID.match(cve_id or ""):
            raise BadRequest("cve_id must look like CVE-2099-0001")
        with self._lock:
            if len(self.runs) >= self.max_runs:
                raise BadRequest("too many runs; try again later")
            run_id = f"run-{next(self._ids):04d}"
            self.runs[run_id] = {"events": [], "status": "running", "cve_id": cve_id}
        self._advance(run_id, lambda: self.graph.run(run_id, {"cve_id": cve_id}))
        return run_id

    def resume(self, run_id: str, approved: bool, by: str) -> None:
        run = self._get(run_id)
        if run["status"] != "waiting":
            raise BadRequest(f"run is {run['status']}, not waiting for approval")
        run["status"] = "running"
        answer = {"approved": bool(approved), "by": str(by)[:60]}
        self._advance(run_id, lambda: self.graph.run(run_id, resume=answer))

    def events(self, run_id: str, after: int = 0) -> list:
        return [e for e in self._get(run_id)["events"] if e[0] > after]

    def status(self, run_id: str) -> dict:
        run = self._get(run_id)
        return {"run_id": run_id, "status": run["status"], "cve_id": run["cve_id"],
                "events": len(run["events"])}

    # --- internals -----------------------------------------------------------------------
    def _get(self, run_id: str) -> dict:
        if run_id not in self.runs:
            raise UnknownRun(run_id)
        return self.runs[run_id]

    def _emit(self, run: dict, event: str, data: dict) -> None:
        run["events"].append((len(run["events"]) + 1, event, data))

    # [snip:advance]
    def _advance(self, run_id: str, action) -> None:
        run = self._get(run_id)
        seen = len(self.saver.threads.get(run_id, []))
        try:
            out = action()
        except Exception as exc:                          # report, never crash the server
            self._emit(run, "error", {"message": f"{type(exc).__name__}: {str(exc)[:160]}"})
            run["status"] = "error"
            self._emit(run, "done", {})
            return
        for cp in self.saver.threads[run_id][seen:]:       # new checkpoints become step events
            if cp["source"] not in ("input", "interrupt", "update_state"):
                note = (cp["state"].get("log") or [""])[-1]
                self._emit(run, "step", {"node": cp["source"], "note": note})
        if out.get("__interrupt__"):
            self._emit(run, "interrupt", out["__interrupt__"][0])
            run["status"] = "waiting"
        else:
            ticket = (out.get("ticket") or {}).get("ticket")
            self._emit(run, "result", {"status": out.get("status"), "ticket": ticket})
            run["status"] = "done"
        self._emit(run, "done", {})
    # [/snip]
