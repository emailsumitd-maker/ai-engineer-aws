from types import SimpleNamespace as NS

import pytest

from aie.agent_eval import check_trajectory, pass_rate, tool_names, wilson


def ai(*names):
    return NS(type="ai", tool_calls=[{"name": n, "args": {}} for n in names])


def test_tool_names_in_order():
    msgs = [NS(type="human"), ai("kev_lookup", "epss_lookup"), NS(type="tool"), ai()]
    assert tool_names(msgs) == ["kev_lookup", "epss_lookup"]


def test_required_forbidden_and_limits():
    msgs = [ai("epss_lookup"), ai("epss_lookup"), ai("epss_lookup")]
    problems = check_trajectory(msgs, required=("kev_lookup",), forbidden=("create_ticket",),
                                max_calls=2)
    assert "never called kev_lookup" in problems
    assert "3 tool calls (limit 2)" in problems
    assert "called epss_lookup more than twice" in problems


def test_clean_path_has_no_problems():
    assert check_trajectory([ai("kev_lookup", "epss_lookup")], required=("kev_lookup",)) == []


def test_wilson_matches_known_values():
    low, high = wilson(7, 8)
    assert low == pytest.approx(0.529, abs=0.01) and high == pytest.approx(0.978, abs=0.01)
    assert wilson(0, 0) == (0.0, 1.0)
    assert wilson(8, 8)[1] == 1.0


def test_more_data_means_a_narrower_interval():
    small, large = pass_rate([True] * 7 + [False]), pass_rate([True] * 700 + [False] * 100)
    assert (large["high"] - large["low"]) < (small["high"] - small["low"]) / 5
