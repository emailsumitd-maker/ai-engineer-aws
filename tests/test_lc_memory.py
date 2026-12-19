from types import SimpleNamespace as NS

from aie.lc_memory import trim_by_turns


def turn(n):
    return [NS(type="human", id=f"h{n}"), NS(type="ai", id=f"a{n}", tool_calls=[1]),
            NS(type="tool", id=f"t{n}a"), NS(type="tool", id=f"t{n}b"), NS(type="ai", id=f"f{n}")]


def history(turns):
    return [m for n in range(turns) for m in turn(n)]


def test_short_history_is_untouched():
    assert [m.id for m in trim_by_turns(history(2), keep_turns=3)] == [m.id for m in history(2)]


def test_old_turns_are_dropped_whole_and_first_message_is_kept():
    kept = [m.id for m in trim_by_turns(history(6), keep_turns=2)]
    assert kept[0] == "h0"                                   # first message pinned
    assert kept[1:] == ["h4", "a4", "t4a", "t4b", "f4", "h5", "a5", "t5a", "t5b", "f5"]


def test_no_tool_result_is_left_without_its_request():
    kept = trim_by_turns(history(7), keep_turns=3)
    types = [m.type for m in kept]
    for i, t in enumerate(types):
        if t == "tool":                  # walk back to the nearest ai: it must have tool_calls
            j = i
            while types[j] == "tool":
                j -= 1
            assert types[j] == "ai" and kept[j].tool_calls
