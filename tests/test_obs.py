import json

import pytest

from aie.obs import ObservedRunner, Tracer, emf, log_line, redact, who
from aie.runs import BadRequest, OfflineRunner
from aie.trace_report import load_spans, percentile, report, slowest


# ---------- redaction and logs ------------------------------------------------------------
@pytest.mark.parametrize("raw, gone", [
    ("Authorization: Bearer abcdefghijklmnop12345", "abcdefghijklmnop12345"),
    ("key AKIAABCDEFGHIJKLMNOP here", "AKIAABCDEFGHIJKLMNOP"),
    ("mail dana.k@example.org please", "dana.k@example.org"),
    ('{"password": "hunter2hunter2"}', "hunter2hunter2"),
    ("t=eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJ4In0.c2lnbmF0dXJl", "eyJhbGci"),
], ids=["bearer", "aws-key", "email", "password", "jwt"])
def test_secrets_never_reach_the_log(raw, gone):
    line = log_line("x", note=raw)
    assert gone not in line and json.loads(line)["event"] == "x"


def test_log_line_is_one_json_object_with_time_and_level():
    parsed = json.loads(log_line("run_started", clock=lambda: 12.3456, run_id="r1"))
    assert parsed == {"ts": 12.346, "level": "info", "event": "run_started", "run_id": "r1"}


def test_user_pseudonym_is_stable_short_and_not_the_id():
    assert who("sub-dana") == who("sub-dana") and len(who("sub-dana")) == 10
    assert "dana" not in who("sub-dana") and who("a") != who("b")


# ---------- EMF -----------------------------------------------------------------------------
def test_emf_line_follows_the_specification_shape():
    line = json.loads(emf("AIE/Agent", {"Service": "api"},
                          {"RunsStarted": 1, "RunDurationMs": 5.5},
                          {"RunDurationMs": "Milliseconds"},
                          clock=lambda: 1700000000.5, run_id="r1"))
    directive = line["_aws"]["CloudWatchMetrics"][0]
    assert line["_aws"]["Timestamp"] == 1700000000500
    assert directive["Namespace"] == "AIE/Agent" and directive["Dimensions"] == [["Service"]]
    assert directive["Metrics"] == [{"Name": "RunsStarted"},
                                    {"Name": "RunDurationMs", "Unit": "Milliseconds"}]
    # every referenced name is a root-level member, as the specification requires
    assert line["Service"] == "api" and line["RunsStarted"] == 1 and line["run_id"] == "r1"


@pytest.mark.parametrize("dims, metrics, units", [
    ({"S": "a"}, {}, None),                             # no metric
    ({"S": ""}, {"M": 1}, None),                        # empty dimension value
    ({"S": 5}, {"M": 1}, None),                         # dimension value not a string
    ({"S": "a"}, {"M": "1"}, None),                     # metric not a number
    ({"S": "a"}, {"M": True}, None),                    # a bool is not a metric
    ({"S": "a"}, {"M": 1}, {"M": "Furlongs"}),          # unknown unit
], ids=["no-metric", "empty-dim", "dim-not-string", "metric-string", "metric-bool", "bad-unit"])
def test_emf_refuses_what_cloudwatch_would_silently_drop(dims, metrics, units):
    with pytest.raises(ValueError):
        emf("N", dims, metrics, units)


# ---------- spans ---------------------------------------------------------------------------
def fake_clock():
    now = [100.0]

    def clock():
        return now[0]
    clock.advance = lambda s: now.__setitem__(0, now[0] + s)
    return clock


def test_nested_spans_share_a_trace_and_know_their_parent():
    clock = fake_clock()
    ids = iter(f"id{i}" for i in range(99))
    t = Tracer(clock=clock, new_id=lambda: next(ids))
    with t.span("run", cve_id="CVE-2099-0001"):
        clock.advance(1)
        with t.span("model_call") as attrs:
            attrs["gen_ai.usage.input_tokens"] = 10
            clock.advance(2)
    inner, outer = t.spans                                   # inner finishes first
    assert inner["parent"] == outer["span_id"] and outer["parent"] is None
    assert inner["trace_id"] == outer["trace_id"]
    assert (inner["duration_ms"], outer["duration_ms"]) == (2000.0, 3000.0)
    assert inner["attrs"]["gen_ai.usage.input_tokens"] == 10


def test_a_failing_span_records_the_error_and_still_raises():
    t = Tracer(clock=fake_clock())
    with pytest.raises(KeyError):
        with t.span("tool_call"):
            raise KeyError("x")
    assert t.spans[0]["status"] == "error" and t.spans[0]["attrs"]["error_type"] == "KeyError"


# ---------- the report ----------------------------------------------------------------------
def test_percentile_is_nearest_rank():
    assert percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 50) == 5
    assert percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10
    assert percentile([], 50) is None


def make_trace(waiting=0.0, fail=False, tokens=(1000, 100)):
    clock = fake_clock()
    t = Tracer(clock=clock)
    try:
        with t.span("run", cve_id="CVE-2099-0001"):
            with t.span("model_call", **{"gen_ai.usage.input_tokens": tokens[0],
                                         "gen_ai.usage.output_tokens": tokens[1]}):
                clock.advance(2)
                if fail:
                    raise TimeoutError
            if waiting:
                with t.span("approval_wait"):
                    clock.advance(waiting)
    except TimeoutError:
        pass
    return t.spans


def test_report_separates_waiting_for_people_from_work_and_prices_tokens():
    spans = make_trace(waiting=60) + make_trace() + make_trace(fail=True)
    r = report(spans, price_in_per_1k=0.5, price_out_per_1k=1.0)
    assert r["runs"] == 3 and r["error_rate"] == pytest.approx(1 / 3, abs=1e-4)
    assert r["run_ms"]["max"] == 62000.0
    assert r["work_ms_without_waiting_for_people"]["max"] == 2000.0
    assert r["tokens_in"] == 3000 and r["errors_by_type"] == {"TimeoutError": 1}
    assert r["cost_per_run"] == pytest.approx((3 * 1.0 * 0.5 + 3 * 0.1 * 1.0) / 3, abs=1e-6)
    assert report(spans)["cost_per_run"] is None             # no price given: no invented cost
    assert slowest(spans, n=1)[0][1] == 62000.0


def test_span_files_round_trip(tmp_path):
    t = Tracer(clock=fake_clock())
    with t.span("run"):
        pass
    t.dump(tmp_path / "s.jsonl")
    assert load_spans(tmp_path / "s.jsonl")[0]["name"] == "run"


# ---------- the runner wrapper --------------------------------------------------------------
def test_observed_runner_logs_and_measures_without_logging_names(tmp_path):
    lines = []
    clock = fake_clock()
    runner = ObservedRunner(OfflineRunner(tmp_path / "t.jsonl"), emit=lines.append, clock=clock)
    run_id = runner.start("CVE-2099-0001")             # urgent: waits for a person
    runner.resume(run_id, True, "dana")
    parsed = [json.loads(x) for x in lines]
    events = [p.get("event") for p in parsed if "event" in p]
    assert events == ["run_started", "run_resumed", "run_finished"]
    metric_lines = [p for p in parsed if "_aws" in p]
    directives = [p["_aws"]["CloudWatchMetrics"][0] for p in metric_lines]
    names = {m["Name"] for d in directives for m in d["Metrics"]}
    assert {"RunsStarted", "Approvals", "RunsFinished", "RunDurationMs"} <= names
    assert "dana" not in "".join(lines)                       # only the pseudonym is logged
    assert [p for p in parsed if p.get("event") == "run_finished"][0]["status"] == "done"


def test_a_rejected_start_is_logged_as_a_warning_and_still_raises(tmp_path):
    lines = []
    runner = ObservedRunner(OfflineRunner(tmp_path / "t.jsonl"), emit=lines.append)
    with pytest.raises(BadRequest):
        runner.start("not-a-cve")
    assert json.loads(lines[0])["event"] == "run_rejected" and "RunsRejected" in lines[1]


def test_finish_is_reported_once(tmp_path):
    lines = []
    runner = ObservedRunner(OfflineRunner(tmp_path / "t.jsonl"), emit=lines.append)
    run_id = runner.start("CVE-2099-0003")                    # needs no approval: ends at once
    runner.status(run_id)
    runner.status(run_id)
    assert sum('"run_finished"' in x for x in lines) == 1


def test_begin_and_end_work_for_spans_that_open_and_close_in_different_calls():
    clock = fake_clock()
    t = Tracer(clock=clock)
    outer = t.begin("run")
    inner = t.begin("model_call", parent=outer["span_id"])
    inner["trace_id"] = outer["trace_id"]
    clock.advance(1.5)
    t.end(inner, TimeoutError("slow"))
    t.end(outer)
    assert [s["name"] for s in t.spans] == ["model_call", "run"]
    assert t.spans[0]["status"] == "error" and t.spans[0]["duration_ms"] == 1500.0
    assert t.spans[0]["parent"] == outer["span_id"]


def test_saved_queries_look_like_logs_insights_queries():
    from aie.insights_queries import QUERIES
    for name, query in QUERIES.items():
        assert name.startswith("aie ") and query.count('"') % 2 == 0
        assert "filter" in query and ("stats" in query or "limit" in query)


def test_waiting_for_a_person_is_not_counted_as_run_time(tmp_path):
    lines, clock = [], fake_clock()
    runner = ObservedRunner(OfflineRunner(tmp_path / "t.jsonl"), emit=lines.append, clock=clock)
    run_id = runner.start("CVE-2099-0001")                    # urgent: now waiting
    clock.advance(600)                                        # ten minutes until a person answers
    runner.resume(run_id, True, "dana")
    finished = [json.loads(x) for x in lines if '"run_finished"' in x][0]
    assert finished["duration_ms"] < 1000                     # about 0, not 600000
