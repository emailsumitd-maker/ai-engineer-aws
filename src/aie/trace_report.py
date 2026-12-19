"""Turn span files into answers: how slow, how costly, how often wrong, where the time goes."""
import json
import math
from collections import defaultdict


def load_spans(path) -> list:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


# [snip:percentile]
def percentile(values: list, p: float):
    """Nearest-rank percentile (p in 0..100). Simple, no interpolation, always a real value."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[rank - 1]
# [/snip]


def report(spans: list, price_in_per_1k=None, price_out_per_1k=None) -> dict:
    runs = [s for s in spans if s["name"] == "run"]
    by_name = defaultdict(list)
    for s in spans:
        by_name[s["name"]].append(s["duration_ms"])
    tokens_in = sum(s["attrs"].get("gen_ai.usage.input_tokens", 0) for s in spans)
    tokens_out = sum(s["attrs"].get("gen_ai.usage.output_tokens", 0) for s in spans)
    cost = None
    if price_in_per_1k is not None and price_out_per_1k is not None:
        cost = tokens_in / 1000 * price_in_per_1k + tokens_out / 1000 * price_out_per_1k
    # [snip:waits]
    waits = defaultdict(float)                       # time spent waiting for a PERSON, per run
    for s in spans:
        if s["name"] == "approval_wait":
            waits[s["parent"]] += s["duration_ms"]
    durations = [r["duration_ms"] for r in runs]
    work = [round(r["duration_ms"] - waits.get(r["span_id"], 0), 1) for r in runs]
    # [/snip]
    errors = [r for r in runs if r["status"] == "error"]
    # where the time goes: sum of each span name's time, relative to total run time
    total = sum(durations) or 1
    share = {n: round(sum(v) / total * 100, 1) for n, v in by_name.items() if n != "run"}
    return {
        "runs": len(runs),
        "error_rate": round(len(errors) / len(runs), 4) if runs else None,
        "run_ms": {"p50": percentile(durations, 50), "p95": percentile(durations, 95),
                   "max": max(durations) if durations else None},
        "work_ms_without_waiting_for_people": {"p50": percentile(work, 50),
                                               "p95": percentile(work, 95),
                                               "max": max(work) if work else None},
        "share_of_run_time_percent": dict(sorted(share.items(), key=lambda kv: -kv[1])),
        "tokens_in": tokens_in, "tokens_out": tokens_out,
        "cost_per_run": None if cost is None or not runs else round(cost / len(runs), 6),
        "errors_by_type": dict(sorted(defaultdict(int, {
            t: sum(1 for r in errors if r["attrs"].get("error_type") == t)
            for t in {r["attrs"].get("error_type", "?") for r in errors}}).items())),
    }


def slowest(spans: list, name: str = "run", n: int = 3) -> list:
    chosen = sorted((s for s in spans if s["name"] == name), key=lambda s: -s["duration_ms"])
    return [(s["trace_id"], s["duration_ms"], s["attrs"].get("cve_id")) for s in chosen[:n]]
