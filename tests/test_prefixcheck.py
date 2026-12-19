from aie.prefixcheck import first_difference


def req(system, q):
    return {"toolConfig": {"t": 1}, "system": [{"text": system}],
            "messages": [{"role": "user", "content": [{"text": q}]}]}


def test_identical_and_question_only_differences():
    assert first_difference(req("rules", "a"), req("rules", "a")) is None
    assert first_difference(req("rules", "a"), req("rules", "b"))["part"] == "messages"


def test_system_difference_is_reported_early():
    d = first_difference(req("rules", "a"), req("Now 10:41 rules", "a"))
    assert d["part"] == "system"
