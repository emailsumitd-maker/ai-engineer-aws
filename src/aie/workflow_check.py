"""Check a GitHub Actions workflow file for the mistakes that matter for a deploy pipeline.

This is not a general linter. It checks six things that, in an AWS pipeline, decide whether a
stranger's pull request can reach your account: stored keys, token permissions, unpinned
third-party actions, pull_request_target, a deploy job without an approval gate, and a deploy
that is not limited to the main branch.
"""
import re

import yaml

SHA = re.compile(r"[0-9a-f]{40}")
AWS_LOGIN = "aws-actions/configure-aws-credentials"
TRUSTED_OWNERS = ("actions", "aws-actions")        # tag allowed; everyone else must use a SHA


def _steps(job):
    return job.get("steps", []) or []


def uses_aws(job) -> bool:
    return any(str(s.get("uses", "")).startswith(AWS_LOGIN) for s in _steps(job))


# [snip:top]
def check_workflow(text: str) -> list:
    doc = yaml.safe_load(text)
    problems = []
    if re.search(r"AWS_(ACCESS_KEY_ID|SECRET_ACCESS_KEY)", text):
        problems.append("stored AWS keys: use role-to-assume with OIDC instead")
    triggers = doc.get(True, doc.get("on", {}))            # PyYAML reads the key `on` as True
    if "pull_request_target" in (triggers if isinstance(triggers, (dict, list)) else [triggers]):
        problems.append("pull_request_target runs with secrets on code from forks")
# [/snip]
    top = doc.get("permissions")
    if top is None or top == "write-all" or (isinstance(top, dict) and "id-token" in top):
        problems.append("top-level permissions must be set, read-only, without id-token")
    # [snip:jobs]
    for name, job in doc.get("jobs", {}).items():
        perms = job.get("permissions", {}) or {}
        wants_token = isinstance(perms, dict) and perms.get("id-token") == "write"
        if uses_aws(job) != wants_token:
            problems.append(f"job {name}: id-token: write only in the job that signs in to AWS")
        if uses_aws(job):
            if "environment" not in job:
                problems.append(f"job {name}: deploy job needs an `environment` (approval gate)")
            if "main" not in str(job.get("if", "")):
                problems.append(f"job {name}: deploy job must be limited to the main branch")
            if "needs" not in job:
                problems.append(f"job {name}: deploy job must `need` the test jobs")
    # [/snip]
        for step in _steps(job):
            ref = str(step.get("uses", ""))
            if not ref or ref.startswith("./") or "@" not in ref:
                continue
            owner, version = ref.split("/")[0], ref.split("@")[1]
            if owner not in TRUSTED_OWNERS and not SHA.fullmatch(version):
                problems.append(f"job {name}: {ref} is not pinned to a full commit SHA")
    return problems
