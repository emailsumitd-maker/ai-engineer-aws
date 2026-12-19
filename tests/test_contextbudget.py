from aie.contextbudget import delegated_cost, inline_cost


def test_inline_cost_by_hand():
    # 12 calls, 2 documents of 3,000 tokens: 1,500 + 4,500 + 10 x 7,500
    assert inline_cost(12, 2, 3000) == 1500 + 4500 + 10 * 7500


def test_delegation_keeps_main_agent_small():
    d = delegated_cost(12, 2, 3000)
    assert d["main"] == 1500 + 11 * 1750
    assert d["total"] == d["main"] + d["sub"]
    assert d["total"] < inline_cost(12, 2, 3000)


def test_saving_shrinks_when_reading_dominates():
    small = 1 - delegated_cost(12, 2, 3000)["total"] / inline_cost(12, 2, 3000)
    large = 1 - delegated_cost(12, 8, 3000)["total"] / inline_cost(12, 8, 3000)
    assert large < small
