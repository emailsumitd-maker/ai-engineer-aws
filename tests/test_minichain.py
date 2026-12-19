import pytest

from aie.minichain import FakeModel, Fallback, Lambda, Parallel, Prompt, Retry


def test_chain_is_a_runnable_and_flattens():
    a, b, c = Lambda(lambda x: x + 1), Lambda(lambda x: x * 2), Lambda(lambda x: x - 3)
    chain = (a | b) | c
    assert len(chain.steps) == 3
    assert chain.invoke(5) == 9
    assert (chain | a).invoke(5) == 10


def test_prompt_model_parser():
    chain = Prompt("Summarise: {text}") | FakeModel(["short"]) | Lambda(str.upper)
    assert chain.invoke({"text": "x"}) == "SHORT"


def test_batch_keeps_order_and_respects_concurrency():
    chain = Lambda(lambda x: x * x)
    assert chain.batch(range(8), max_concurrency=2) == [0, 1, 4, 9, 16, 25, 36, 49]


def test_stream_only_streams_last_step():
    model = FakeModel(["one two three"])
    chain = Prompt("{q}") | model
    assert list(chain.stream({"q": "hi"})) == ["one", "two", "three"]


def test_callbacks_see_every_step_in_order():
    events = []
    chain = Prompt("{q}") | FakeModel(["ok"]) | Lambda(str.upper)
    chain.invoke({"q": "a"}, callbacks=[lambda kind, step, x: events.append((kind, type(step).__name__))])
    assert events == [("start", "Prompt"), ("end", "Prompt"), ("start", "FakeModel"),
                      ("end", "FakeModel"), ("start", "Lambda"), ("end", "Lambda")]


def test_retry_recovers_then_gives_up():
    flaky = FakeModel(["fine"], fail_first=2)
    assert Retry(flaky, attempts=3).invoke("x") == "fine"
    assert flaky.calls == 3
    always = FakeModel(["fine"], fail_first=9)
    with pytest.raises(TimeoutError):
        Retry(always, attempts=3).invoke("x")
    assert always.calls == 3


def test_retry_does_not_catch_other_errors():
    boom = Lambda(lambda x: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        Retry(boom, attempts=3).invoke(1)


def test_fallback_uses_backup():
    down = FakeModel(["x"], fail_first=99)
    backup = FakeModel(["from backup"])
    assert Fallback(down, [backup]).invoke("q") == "from backup"


def test_parallel_gives_dict():
    both = Parallel({"upper": Lambda(str.upper), "length": Lambda(len)})
    assert both.invoke("abc") == {"upper": "ABC", "length": 3}
