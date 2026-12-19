from aie.minipolicy import Request, Rule, evaluate

PERMIT = Rule("permit", "p", lambda r: r.tool == "x")
FORBID = Rule("forbid", "f", lambda r: r.args.get("bad"))


def test_default_is_deny():
    assert evaluate([], Request("a", "x")) == ("deny", "default deny")
    assert evaluate([PERMIT], Request("a", "y")) == ("deny", "default deny")


def test_a_matching_permit_allows():
    assert evaluate([PERMIT], Request("a", "x")) == ("allow", "p")


def test_forbid_beats_permit_whatever_the_order():
    request = Request("a", "x", {"bad": True})
    assert evaluate([PERMIT, FORBID], request) == ("deny", "f")
    assert evaluate([FORBID, PERMIT], request) == ("deny", "f")


def test_adding_a_rule_never_widens_what_forbid_blocks():
    request = Request("a", "x", {"bad": True})
    extra = Rule("permit", "everything", lambda r: True)
    assert evaluate([FORBID, extra], request)[0] == "deny"
