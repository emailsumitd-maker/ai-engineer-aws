"""The Runner interface (see runs.py) on REAL LangGraph.

A run executes in a background thread so the API can answer while the graph works; events are
appended as chunks arrive, and the SSE route streams them. Use a DynamoDB checkpointer so a
paused run survives a restart. The thread-and-lock handling is deliberately plain.
"""
import itertools
import threading

from langgraph.types import Command

from .runs import CVE_ID, BadRequest, UnknownRun
from .sse import chunk_to_event


class LiveRunner:
    def __init__(self, graph, max_runs: int = 100):
        self.graph, self.max_runs = graph, max_runs
        self.runs: dict = {}
        self._ids = itertools.count(1)
        self._lock = threading.Lock()

    def start(self, cve_id: str) -> str:
        if not CVE_ID.match(cve_id or ""):
            raise BadRequest("cve_id must look like CVE-2099-0001")
        with self._lock:
            if len(self.runs) >= self.max_runs:
                raise BadRequest("too many runs; try again later")
            run_id = f"run-{next(self._ids):04d}"
            self.runs[run_id] = {"events": [], "status": "running", "cve_id": cve_id}
        self._launch(run_id, {"cve_id": cve_id})
        return run_id

    def resume(self, run_id: str, approved: bool, by: str) -> None:
        run = self._get(run_id)
        with self._lock:
            if run["status"] != "waiting":
                raise BadRequest(f"run is {run['status']}, not waiting for approval")
            run["status"] = "running"
        self._launch(run_id, Command(resume={"approved": bool(approved), "by": str(by)[:60]}))

    def events(self, run_id: str, after: int = 0) -> list:
        return [e for e in list(self._get(run_id)["events"]) if e[0] > after]

    def status(self, run_id: str) -> dict:
        run = self._get(run_id)
        return {"run_id": run_id, "status": run["status"], "cve_id": run["cve_id"],
                "events": len(run["events"])}

    def _get(self, run_id: str) -> dict:
        if run_id not in self.runs:
            raise UnknownRun(run_id)
        return self.runs[run_id]

    def _emit(self, run: dict, event: str, data: dict) -> None:
        run["events"].append((len(run["events"]) + 1, event, data))

    def _launch(self, run_id: str, graph_input) -> None:
        threading.Thread(target=self._work, args=(run_id, graph_input), daemon=True).start()

    # [snip:work]
    def _work(self, run_id: str, graph_input) -> None:
        run = self.runs[run_id]
        config = {"configurable": {"thread_id": run_id}, "recursion_limit": 25}
        status = "done"
        try:
            for chunk in self.graph.stream(graph_input, config, version="v2",
                                           stream_mode=["updates", "messages", "custom"]):
                translated = chunk_to_event(chunk)
                if translated:
                    self._emit(run, *translated)
                    if translated[0] == "interrupt":
                        status = "waiting"
            if status == "done":
                values = self.graph.get_state(config).values
                ticket = (values.get("ticket") or {}).get("ticket")
                self._emit(run, "result", {"status": values.get("status"), "ticket": ticket})
        except Exception as exc:                          # report, never crash the thread
            self._emit(run, "error", {"message": f"{type(exc).__name__}: {str(exc)[:160]}"})
            status = "error"
        self._emit(run, "done", {})
        run["status"] = status
    # [/snip]
