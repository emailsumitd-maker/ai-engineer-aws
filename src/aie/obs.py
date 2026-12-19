"""Observability in plain Python: structured logs, spans, CloudWatch metrics, safe redaction.

  redact(text)           masks things that must never reach a log (keys, tokens, e-mails)
  log_line(...)          ONE JSON object per line; the shape CloudWatch Logs Insights reads
  emf(...)               a log line that CloudWatch ALSO turns into metrics (Embedded Metric
                         Format, EMF); no extra API call, no agent
  Tracer / span          nested timed steps (a run, a model call, a tool call) as JSON lines
  ObservedRunner         wraps any Runner (runs.py) and logs/measures its runs
Nothing here needs AWS: on ECS the container's standard output goes to CloudWatch Logs.
"""
import hashlib
import json
import re
import time
import uuid
from contextlib import contextmanager

# ---- 1. never log secrets ---------------------------------------------------------------
# [snip:redact]
REDACTIONS = [
    (re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]*"), "[jwt]"),
# [/snip]
    (re.compile(r"(?i)bearer\s+[A-Za-z0-9._~+/=-]{8,}"), "Bearer [token]"),
    (re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), "[aws-key-id]"),
    (re.compile(r"(?i)(secret|password|passwd|token|api[_-]?key)(\"?\s*[:=]\s*\"?)[^\s\",;]{4,}"),
     r"\1\2[hidden]"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[email]"),
]


def redact(text: str) -> str:
    for pattern, replacement in REDACTIONS:
        text = pattern.sub(replacement, text)
    return text


def who(sub: str) -> str:
    """A stable, short pseudonym for a user id: lets you count users without storing ids."""
    return hashlib.sha256(sub.encode()).hexdigest()[:10]


# ---- 2. structured logs -----------------------------------------------------------------
# [snip:logline]
def log_line(event: str, level: str = "info", clock=time.time, **fields) -> str:
    clean = {k: (redact(v) if isinstance(v, str) else v) for k, v in fields.items()}
    return json.dumps({"ts": round(clock(), 3), "level": level, "event": event, **clean},
                      ensure_ascii=False, default=str)
# [/snip]


# ---- 3. metrics through logs (Embedded Metric Format) -------------------------------------
UNITS = {"Count", "Milliseconds", "Seconds", "Bytes", "Percent", "None"}


def emf(namespace: str, dimensions: dict, metrics: dict, units: dict = None,
        clock=time.time, **props) -> str:
    """One EMF log line. `metrics` maps name -> number; `dimensions` maps name -> string value.
    Rules from the CloudWatch EMF specification: dimension values are strings; metric values
    are numbers; at most 30 dimensions per set and 100 metrics per line."""
    # [snip:emf_checks]
    units = units or {}
    if not metrics or len(metrics) > 100 or len(dimensions) > 30:
        raise ValueError("1 to 100 metrics and at most 30 dimensions")
    for name, value in metrics.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"metric {name} must be a number")
    for name, value in dimensions.items():
        if not isinstance(value, str) or not value:
            raise ValueError(f"dimension {name} must be a non-empty string")
    if set(units.values()) - UNITS:
        raise ValueError(f"unit must be one of {sorted(UNITS)}")
    # [/snip]
    # [snip:emf_body]
    directive = {"Namespace": namespace, "Dimensions": [list(dimensions)],
                 "Metrics": [{"Name": n, **({"Unit": units[n]} if n in units else {})}
                             for n in metrics]}
    body = {"_aws": {"Timestamp": int(clock() * 1000), "CloudWatchMetrics": [directive]},
            **dimensions, **metrics, **props}
    return json.dumps(body, ensure_ascii=False)
    # [/snip]


# ---- 4. spans ---------------------------------------------------------------------------
class Tracer:
    """Collects nested spans. Attribute names follow the OpenTelemetry GenAI conventions where
    one exists (gen_ai.request.model, gen_ai.usage.input_tokens ...)."""

    def __init__(self, clock=time.time, new_id=lambda: uuid.uuid4().hex[:16]):
        self.clock, self.new_id = clock, new_id
        self.spans: list = []
        self._stack: list = []

    # [snip:span]
    def begin(self, name: str, parent: str = None, **attrs) -> dict:
        """Start a span by hand (callbacks need this: start and end arrive separately)."""
        top = self._stack[-1] if self._stack else None
        record = {"trace_id": top["trace_id"] if top else self.new_id(),
                  "span_id": self.new_id(), "parent": parent or (top["span_id"] if top else None),
                  "name": name, "start": self.clock(), "attrs": dict(attrs), "status": "ok"}
        return record
    # [/snip]

    def end(self, record: dict, error: BaseException = None) -> None:
        if error is not None:
            record["status"] = "error"
            record["attrs"]["error_type"] = type(error).__name__
        record["end"] = self.clock()
        record["duration_ms"] = round((record["end"] - record["start"]) * 1000, 1)
        self.spans.append(record)

    # [snip:spanctx]
    @contextmanager
    def span(self, name: str, **attrs):
        record = self.begin(name, **attrs)
        self._stack.append(record)
        try:
            yield record["attrs"]                           # the body may add attributes
        except Exception as exc:
            self.end(record, exc)
            raise
        else:
            self.end(record)
        finally:
            self._stack.pop()
    # [/snip]

    def dump(self, path) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            for record in self.spans:
                fh.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")


# ---- 5. wrap a runner -------------------------------------------------------------------
class ObservedRunner:
    """Logs what happens to each run and publishes metrics. RunDurationMs is WORK time: the
    time a run spent waiting for a person's approval is subtracted. `emit` receives one line
    of text (the server passes `print`, so lines go to standard output, then to CloudWatch)."""

    def __init__(self, runner, emit=print, namespace="AIE/Agent", clock=time.time):
        self.runner, self.emit, self.namespace, self.clock = runner, emit, namespace, clock
        self.started: dict = {}
        self.finished: set = set()
        self.paused_at: dict = {}                          # run_id -> when it began waiting
        self.waited: dict = {}                             # run_id -> seconds spent waiting

    def _user(self) -> str:
        from .api_prod import current_user
        user = current_user.get()
        return who(user["sub"]) if user else "-"

    def _metrics(self, **values) -> None:
        self.emit(emf(self.namespace, {"Service": "api"}, values,
                      {k: ("Milliseconds" if k.endswith("Ms") else "Count") for k in values},
                      clock=self.clock))

    def start(self, cve_id: str) -> str:
        try:
            run_id = self.runner.start(cve_id)
        except Exception as exc:
            self.emit(log_line("run_rejected", "warning", error_type=type(exc).__name__,
                               user=self._user(), clock=self.clock))
            self._metrics(RunsRejected=1)
            raise
        self.started[run_id] = self.clock()
        self.emit(log_line("run_started", run_id=run_id, cve_id=cve_id, user=self._user(),
                           clock=self.clock))
        self._metrics(RunsStarted=1)
        self._check_finished(run_id)
        return run_id

    def resume(self, run_id: str, approved: bool, by: str) -> None:
        if run_id in self.paused_at:                       # waiting for a person is not work
            self.waited[run_id] = self.waited.get(run_id, 0) + self.clock() - \
                self.paused_at.pop(run_id)
        self.runner.resume(run_id, approved, by)
        self.emit(log_line("run_resumed", run_id=run_id, approved=approved, approver=who(by),
                           clock=self.clock))
        self._metrics(Approvals=int(approved), Rejections=int(not approved))
        self._check_finished(run_id)

    def status(self, run_id: str) -> dict:
        result = self.runner.status(run_id)
        self._check_finished(run_id, result)
        return result

    def events(self, run_id: str, after: int = 0) -> list:
        return self.runner.events(run_id, after)

    def _check_finished(self, run_id: str, result: dict = None) -> None:
        result = result or self.runner.status(run_id)
        if result["status"] == "waiting":
            self.paused_at.setdefault(run_id, self.clock())
        if result["status"] in ("done", "error") and run_id not in self.finished:
            self.finished.add(run_id)
            # [snip:work_time]
            elapsed = self.clock() - self.started.get(run_id, self.clock())
            took = round((elapsed - self.waited.get(run_id, 0)) * 1000, 1)     # work time only
            failed = result["status"] == "error"
            self.emit(log_line("run_finished", "error" if failed else "info", run_id=run_id,
                               status=result["status"], duration_ms=took, events=result["events"],
                               clock=self.clock))
            self._metrics(RunsFinished=1, RunErrors=int(failed), RunDurationMs=took)
            # [/snip]
