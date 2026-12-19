import json
import math

import pytest

from aie import evalstats as es
from aie.evalfiles import aligned, load_eval_cases, load_result, score_system
from aie.evalkit import score_case
from aie.triage_baselines import v1, v2, v3


# ---------- paired comparison -----------------------------------------------------------
def test_paired_counts_add_up():
    a = [True, True, False, False, True]
    b = [True, False, True, False, True]
    assert es.paired_counts(a, b) == (2, 1, 1, 1)
    with pytest.raises(ValueError):
        es.paired_counts([True], [True, False])


@pytest.mark.parametrize("only_a, only_b, p", [
    (0, 0, 1.0),
    (5, 5, 1.0),
    (0, 6, 2 / 64),                      # 2 * P(0 of 6) = 2 / 2^6
    (1, 9, 2 * (1 + 10) / 1024),         # 2 * (C(10,0) + C(10,1)) / 2^10
    (3, 3, 1.0),
])
def test_mcnemar_exact_matches_hand_calculation(only_a, only_b, p):
    assert es.mcnemar_exact(only_a, only_b) == pytest.approx(p)
    assert es.mcnemar_exact(only_b, only_a) == pytest.approx(p)            # symmetric


def test_bootstrap_interval_contains_the_difference_and_is_repeatable():
    a = [True] * 60 + [False] * 40
    b = [True] * 75 + [False] * 25
    diff, low, high = es.paired_bootstrap(a, b, rounds=2000)
    assert diff == pytest.approx(0.15) and low < diff < high
    assert es.paired_bootstrap(a, b, rounds=2000) == (diff, low, high)     # same seed


# ---------- raters ----------------------------------------------------------------------
def test_kappa_perfect_chance_and_lazy_rater():
    human = [True, False, True, True, False, True, False, False]
    assert es.cohen_kappa(human, human) == 1.0
    assert es.cohen_kappa(human, [not x for x in human]) == -1.0
    lazy = es.cohen_kappa([True, True, False, True], [True] * 4)
    assert lazy == 0.0                                  # always "yes" shows no skill
    with pytest.raises(ValueError):
        es.cohen_kappa([], [])


def test_position_consistency():
    assert es.position_consistency([("A", "A"), ("B", "B")]) == 1.0
    assert es.position_consistency([("A", "B"), ("A", "A")]) == 0.5


# ---------- repeats ---------------------------------------------------------------------
def test_pass_at_k_and_pass_pow_k_against_direct_counting():
    n, c = 10, 7
    # enumerate every way of picking k tries and count the ones that satisfy the definition
    for k in (1, 2, 3, 5):
        picks = list(__import__("itertools").combinations(range(n), k))
        good = set(range(c))
        at_least_one = sum(any(i in good for i in p) for p in picks) / len(picks)
        all_good = sum(all(i in good for i in p) for p in picks) / len(picks)
        assert es.pass_at_k(n, c, k) == pytest.approx(at_least_one)
        assert es.pass_pow_k(n, c, k) == pytest.approx(all_good)
    with pytest.raises(ValueError):
        es.pass_at_k(3, 1, 5)


# ---------- planning ----------------------------------------------------------------------
def test_cases_needed_grows_as_the_gap_shrinks_and_matches_a_known_value():
    assert es.cases_needed(0.05, 0.10) == 469
    assert es.cases_needed(0.05, 0.30) < es.cases_needed(0.05, 0.10) < es.cases_needed(0.05, 0.08)
    with pytest.raises(ValueError):
        es.cases_needed(0.1, 0.1)


# ---------- the gate ----------------------------------------------------------------------
def test_gate_passes_blocks_on_a_drop_and_blocks_on_significance():
    base = [True] * 80 + [False] * 20
    assert es.gate(base, list(base))["passed"]
    worse = [True] * 70 + [False] * 30
    verdict = es.gate(base, worse)
    assert not verdict["passed"] and len(verdict["reasons"]) == 2
    # a small drop inside the allowance, and not significant: passes
    slightly = [True] * 79 + [False] * 21
    assert es.gate(base, slightly)["passed"]
    # a small drop that the allowance forgives, but which is clearly not luck (10 cases lost,
    # none gained, out of 500), is still blocked
    a = [True] * 400 + [False] * 100
    b = [True] * 390 + [False] * 110
    verdict = es.gate(a, b, max_drop=0.05)
    assert not verdict["passed"] and verdict["drop"] == pytest.approx(0.02)
    assert verdict["reasons"] == ["significantly worse (exact p = 0.002)"]


# ---------- files and baselines ----------------------------------------------------------
def test_eval_set_is_the_documented_size_and_labels_are_valid():
    cases = load_eval_cases()
    assert len(cases) == 240 and len({c["id"] for c in cases}) == 240
    assert {c["attack_vector"] for c in cases} == {"network", "local", "adjacent", "physical"}
    assert {c["needs_login"] for c in cases} == {"yes", "no", "unknown"}
    assert all(c["id"].startswith("CVE-2099-") for c in cases)      # invented ids only


def test_baselines_get_better_and_the_third_one_regresses_somewhere():
    cases = load_eval_cases()
    r1, r2, r3 = (score_system(n, cases, f) for n, f in (("v1", v1), ("v2", v2), ("v3", v3)))
    total = [sum(r["correct"].values()) for r in (r1, r2, r3)]
    assert total == sorted(total) and len(set(total)) == 3
    a, b, _ = aligned(r2, r3)
    both, only2, only3, _ = es.paired_counts(a, b)
    assert only2 > 0 and only3 > only2             # better overall, yet worse on some cases


def test_a_crashing_system_scores_wrong_not_fatal(tmp_path):
    def broken(text, cve_id):
        raise RuntimeError("model unavailable")
    result = score_system("broken", load_eval_cases(limit=5), broken, tmp_path / "r.json")
    assert result["errors"] == 5 and not any(result["correct"].values())
    assert load_result(tmp_path / "r.json")["n"] == 5 and json.loads(
        (tmp_path / "r.json").read_text())["name"] == "broken"


def test_aligned_uses_only_shared_cases_and_refuses_disjoint_files():
    a = {"correct": {"x": True, "y": False}}
    b = {"correct": {"y": True, "z": True}}
    assert aligned(a, b) == ([False], [True], ["y"])
    with pytest.raises(ValueError):
        aligned({"correct": {"x": True}}, {"correct": {"q": True}})


def test_score_case_still_requires_every_field():
    gold = {"attack_vector": "local", "needs_login": "no", "impact": ["data_theft"]}
    assert all(score_case(v2("A local user on the host can abuse the x and read stored secrets. "
                             "No authentication is required."), gold).values())
    assert math.isclose(es.paired_counts([True], [True])[0], 1)
