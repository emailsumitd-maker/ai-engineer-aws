"""Offline tests for the cost-lever helpers (made-up rates; no AWS)."""
import json

import pytest

from aie import costlevers as c

RATES = dict(rate_in=1.0, rate_write=1.25, rate_read=0.1)   # per token, made up for the test


def test_cache_saving_arithmetic():
    r = c.cache_saving(1000, 10, **RATES)
    assert r["plain"] == 10_000
    assert r["cached"] == pytest.approx(1000 * 1.25 + 9 * 1000 * 0.1)   # 2,150
    assert r["saving_pct"] == pytest.approx(78.5)


def test_break_even_is_two_calls_with_a_25_percent_write_premium():
    assert c.break_even_calls(**RATES) == 2
    assert c.break_even_calls(rate_in=1.0, rate_write=3.0, rate_read=0.1) == 4


def test_caching_that_never_pays_is_refused():
    with pytest.raises(ValueError):
        c.break_even_calls(rate_in=1.0, rate_write=1.2, rate_read=1.0)


def test_cache_point_goes_after_the_text_it_covers():
    assert c.with_cache_point("rules")[1] == {"cachePoint": {"type": "default"}}


def test_usage_report_adds_cached_tokens_back():
    u = {"inputTokens": 120, "cacheReadInputTokens": 880, "cacheWriteInputTokens": 0}
    r = c.cache_report(u)
    assert r["total_input"] == 1000 and r["hit_share"] == pytest.approx(0.88)
    assert c.cache_report({})["hit_share"] == 0.0


def test_batch_lines_are_valid_jsonl_with_unique_ids():
    lines = c.batch_lines({"a1": "hello", "a2": "world"}, system="Be brief.", max_tokens=50)
    recs = [json.loads(x) for x in lines]
    assert [r["recordId"] for r in recs] == ["a1", "a2"]
    body = recs[0]["modelInput"]
    assert body["system"] == [{"text": "Be brief."}] and body["inferenceConfig"]["maxTokens"] == 50
    assert all("\n" not in x for x in lines)
