from aie.minidspy import Predict, Signature, ToyLM, accuracy, compile_demos
from aie.triage_gen import make_cases

SIG = Signature("Name the attack vector.", ["description"], ["attack_vector"])


def data():
    return [{"description": c["text"], "attack_vector": c["attack_vector"]}
            for c in make_cases(200, 41, 7000)]


def test_the_prompt_has_instructions_demos_and_an_open_question():
    m = Predict(SIG, ToyLM("description", "attack_vector"),
                demos=[{"description": "a b", "attack_vector": "local"}])
    prompt = m.prompt(description="c d")
    parts = prompt.split("\n\n")
    assert parts[0] == "Name the attack vector."
    assert "description: a b\nattack_vector: local" in parts[1]
    assert parts[-1] == "description: c d\nattack_vector:"


def test_with_no_demos_the_toy_model_knows_nothing():
    m = Predict(SIG, ToyLM("description", "attack_vector"))
    assert m(description="anything at all")["attack_vector"] == "unknown"


def test_the_toy_model_copies_the_most_similar_demo():
    demos = [{"description": "remote request to the vpn gateway", "attack_vector": "network"},
             {"description": "usb stick in the machine", "attack_vector": "physical"}]
    m = Predict(SIG, ToyLM("description", "attack_vector"), demos=demos)
    assert m(description="a usb stick plugged in")["attack_vector"] == "physical"


def test_compilation_never_scores_worse_on_dev_than_no_demos_and_is_repeatable():
    cases = data()
    train, dev = cases[:100], cases[100:150]
    m = Predict(SIG, ToyLM("description", "attack_vector"))
    base = accuracy(m, dev, "description", "attack_vector")
    best, log = compile_demos(m, train, dev, "description", "attack_vector", k=6, tries=15)
    assert best >= base and best == max(log) and len(m.demos) == 6
    m2 = Predict(SIG, ToyLM("description", "attack_vector"))
    assert compile_demos(m2, train, dev, "description", "attack_vector", k=6, tries=15)[0] == best


def test_function_to_tool_schema_and_errors():
    import importlib.util
    import pathlib
    spec = importlib.util.spec_from_file_location(
        "f2t", pathlib.Path(__file__).parents[1] / "ch41" / "02_function_to_tool.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    d = m.tool_description(m.kev_status)
    assert d["name"] == "kev_status" and d["input_schema"]["required"] == ["cve_id"]
    assert d["input_schema"]["properties"]["strict"] == {"type": "boolean"}
    assert m.run_tool_call(m.kev_status, {"cve_id": "CVE-2099-0001"}) == "listed"
    assert m.run_tool_call(m.kev_status, {"cve_id": "x"}) == "unknown"
    assert m.run_tool_call(m.kev_status, {"cve_id": "x", "strict": True}).startswith("error: KeyError")
    assert "unexpected ['id']" in m.run_tool_call(m.kev_status, {"id": "x"})
