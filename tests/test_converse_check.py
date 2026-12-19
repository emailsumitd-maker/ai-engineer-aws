from aie.converse_check import check_messages

U = lambda t: {"role": "user", "content": [{"text": t}]}
A = lambda *ids: {"role": "assistant", "content": [{"toolUse": {"toolUseId": i, "name": "t", "input": {}}} for i in ids]}
R = lambda *ids: {"role": "user", "content": [{"toolResult": {"toolUseId": i, "content": []}} for i in ids]}


def test_valid_and_invalid_conversations():
    assert check_messages([U("q"), A("a"), R("a")]) == []
    assert check_messages([U("q"), A("a", "b"), R("a", "b")]) == []
    assert any("one message" in p for p in check_messages([U("q"), A("a", "b"), R("a")]))
    assert any("two 'user'" in p for p in check_messages([U("q"), A("a", "b"), R("a"), R("b")]))
    assert check_messages([A("a"), R("a")])[0].startswith("message 1")
