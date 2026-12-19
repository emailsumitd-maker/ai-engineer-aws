import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from aie import release
from aie.trust_policy import (AUDIENCE, HOST, build_trust_policy, check_trust_policy,
                              sub_claim)
from aie.workflow_check import check_workflow

ROOT = Path(__file__).resolve().parents[1]
ARN = f"arn:aws:iam::123456789012:oidc-provider/{HOST}"
WORKFLOW = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


# ---------- trust policy ----------------------------------------------------------------------
def test_sub_claims_have_the_documented_shape():
    assert sub_claim("me/repo", environment="production") == "repo:me/repo:environment:production"
    assert sub_claim("me/repo", branch="main") == "repo:me/repo:ref:refs/heads/main"


@pytest.mark.parametrize("kw", [dict(), dict(environment="a", branch="b")])
def test_exactly_one_of_branch_or_environment(kw):
    with pytest.raises(ValueError):
        sub_claim("me/repo", **kw)


def test_a_bad_repo_name_is_refused():
    with pytest.raises(ValueError):
        sub_claim("me/repo:*", branch="main")


def test_the_built_policy_matches_the_github_documentation():
    policy = build_trust_policy(ARN, "me/repo", environment="production")
    stmt = policy["Statement"][0]
    assert stmt["Action"] == "sts:AssumeRoleWithWebIdentity"
    assert stmt["Condition"]["StringEquals"][f"{HOST}:aud"] == AUDIENCE
    assert check_trust_policy(policy) == []


def _policy(**changes):
    policy = build_trust_policy(ARN, "me/repo", environment="production")
    cond = policy["Statement"][0]["Condition"]
    for key, value in changes.items():
        if value is None:
            cond["StringEquals"].pop(f"{HOST}:{key}")
        else:
            cond["StringEquals"][f"{HOST}:{key}"] = value
    return policy


@pytest.mark.parametrize("changes, expect", [
    (dict(sub=None), "no condition on sub"),
    (dict(aud=None), "no condition on aud"),
    (dict(sub="repo:me/*"), "does not name one exact repository"),
    (dict(sub="repo:me/repo"), "not a branch or environment"),
    (dict(sub="repo:me/repo:*"), "wildcard"),
    (dict(sub="repo:me/repo:ref:refs/heads/*"), "wildcard"),
], ids=["no_sub", "no_aud", "owner_wildcard", "repo_only", "star", "branch_star"])
def test_dangerous_policies_are_caught(changes, expect):
    assert any(expect in p for p in check_trust_policy(_policy(**changes)))


def test_a_foreign_provider_is_caught():
    policy = _policy()
    policy["Statement"][0]["Principal"]["Federated"] = "arn:aws:iam::1:oidc-provider/evil.example"
    assert any("not the GitHub OIDC provider" in p for p in check_trust_policy(policy))


# ---------- workflow check --------------------------------------------------------------------
def test_the_course_workflow_passes_its_own_check():
    assert check_workflow(WORKFLOW) == []


def edited(fn):
    doc = yaml.safe_load(WORKFLOW)
    fn(doc)
    return yaml.safe_dump(doc, sort_keys=False)


@pytest.mark.parametrize("mutate, expect", [
    (lambda d: d.update(permissions="write-all"), "top-level permissions"),
    (lambda d: d["jobs"]["deploy"].pop("environment"), "environment"),
    (lambda d: d["jobs"]["deploy"].pop("if"), "main branch"),
    (lambda d: d["jobs"]["deploy"].pop("needs"), "need"),
    (lambda d: d["jobs"]["deploy"].pop("permissions"), "id-token"),
    (lambda d: d["jobs"]["test"].update(permissions={"id-token": "write"}), "id-token"),
    (lambda d: d["jobs"]["test"]["steps"].append({"uses": "someone/tool@v1"}), "pinned"),
], ids=["write_all", "no_env", "no_main", "no_needs", "no_token", "token_in_test", "unpinned"])
def test_pipeline_mistakes_are_caught(mutate, expect):
    assert any(expect in p for p in check_workflow(edited(mutate)))


def test_stored_keys_and_pull_request_target_are_caught():
    keyed = WORKFLOW + "\n# env: AWS_SECRET_ACCESS_KEY: ${{ secrets.X }}\n"
    assert any("stored AWS keys" in p for p in check_workflow(keyed))
    bad = edited(lambda d: d.update({True: {"pull_request_target": None}}))
    assert any("pull_request_target" in p for p in check_workflow(bad))


# ---------- release record --------------------------------------------------------------------
SHA = "a" * 40
EVAL = {"name": "v3", "correct": {"a": True, "b": True, "c": False}}
GATE = {"passed": True, "p": 0.0201}
MODELS = {"fast": "model-a", "smart": "model-b"}


def manifest(**kw):
    args = dict(git_sha=SHA, models=MODELS, guardrail_version="3", eval_result=EVAL, gate=GATE,
                clock=lambda: 0)
    args.update(kw)
    return release.build_manifest(**args)


def test_a_complete_release_record_is_accepted():
    m = manifest()
    assert release.check_manifest(m) == []
    assert m["image_tag"] == "a" * 12 and m["created"] == "1970-01-01T00:00:00Z"
    assert m["eval"] == {"system": "v3", "cases": 3, "all_fields_right": 2,
                         "gate_passed": True, "gate_p": 0.0201}


@pytest.mark.parametrize("kw, expect", [
    (dict(guardrail_version="DRAFT"), "numbered version"),
    (dict(git_sha="abc"), "40-character"),
    (dict(models={"fast": "x", "smart": ""}), "every model id"),
    (dict(gate={"passed": False, "p": 0.001}), "gate did not pass"),
], ids=["draft", "short_sha", "empty_model", "gate_failed"])
def test_an_incomplete_release_is_refused(kw, expect):
    assert any(expect in p for p in release.check_manifest(manifest(**kw)))


def test_diff_shows_what_changed_and_ignores_the_time(tmp_path):
    old, new = manifest(), manifest(guardrail_version="4", clock=lambda: 99)
    assert release.diff(old, new) == {"guardrail_version": ("3", "4")}
    release.save(new, tmp_path / "r.json")
    assert json.loads((tmp_path / "r.json").read_text())["guardrail_version"] == "4"


# ---------- the evaluation step, run as the pipeline runs it ----------------------------------
def run_gate(system, tmp_path):
    env = {"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"}
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "ci_eval.py"), "--system", system,
         "--baseline", str(ROOT / "data" / "eval" / "baseline_v2.json"),
         "--out", str(tmp_path / "c.json")],
        capture_output=True, text=True, env=env, cwd=ROOT)


@pytest.mark.skipif(not (ROOT / "data" / "eval" / "triage_eval_240.jsonl").exists(),
                    reason="run scripts/make_triage_eval.py and scripts/freeze_baseline.py")
def test_the_gate_exit_codes_stop_a_worse_system(tmp_path):
    better, worse = run_gate("v3", tmp_path), run_gate("v1", tmp_path)
    assert better.returncode == 0 and "GATE: PASS" in better.stdout
    assert worse.returncode == 1 and "GATE: FAIL" in worse.stdout
