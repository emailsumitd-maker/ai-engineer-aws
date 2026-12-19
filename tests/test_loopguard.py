from aie.loopguard import LoopDetector, cut_at_stop


def test_cuts_invented_observation():
    reply = ("Thought: look it up\nAction: kev_lookup\nAction Input: CVE-2099-0001\n"
             "Observation: {'in_kev': False}")
    assert cut_at_stop(reply).endswith("CVE-2099-0001")
    assert "Observation" not in cut_at_stop(reply)


def test_leaves_clean_reply_alone():
    assert cut_at_stop("Final Answer: ok") == "Final Answer: ok"


def test_earliest_stop_wins():
    assert cut_at_stop("a\nObservation: x\nSTOP: y", ("\nSTOP:", "\nObservation:")) == "a"


def test_detector_allows_two_then_blocks():
    d = LoopDetector(max_repeats=2)
    assert d.check("kev", {"cve_id": "A"}) is None
    assert d.check("kev", {"cve_id": "A"}) is None
    assert d.check("kev", {"cve_id": "A"}).startswith("STOP")


def test_detector_distinguishes_arguments_and_order():
    d = LoopDetector(max_repeats=1)
    assert d.check("kev", {"a": 1, "b": 2}) is None
    assert d.check("kev", {"cve_id": "B"}) is None
    assert d.check("kev", {"b": 2, "a": 1}).startswith("STOP")
