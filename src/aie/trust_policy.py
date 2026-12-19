"""The trust policy that lets ONE GitHub repository, from ONE branch or environment, become an
AWS role. No access keys are stored anywhere.

How it works (GitHub docs, "Configuring OpenID Connect in Amazon Web Services"): GitHub gives
each workflow run a short-lived signed token; AWS checks it against an IAM OIDC provider for
https://token.actions.githubusercontent.com and, if the role's trust policy conditions match,
returns temporary credentials. The conditions are the ONLY thing that stops somebody else's
repository from using your role, so they are built and checked here, not typed by hand.
"""
import re

HOST = "token.actions.githubusercontent.com"
AUDIENCE = "sts.amazonaws.com"
_REPO = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+")


# [snip:sub]
def sub_claim(repo: str, environment: str = None, branch: str = None) -> str:
    """The value of the token's `sub` claim for a run from this branch or environment."""
    if not _REPO.fullmatch(repo):
        raise ValueError(f"repo must look like OWNER/REPO, got {repo!r}")
    if bool(environment) == bool(branch):
        raise ValueError("give exactly one of environment or branch")
    return (f"repo:{repo}:environment:{environment}" if environment
            else f"repo:{repo}:ref:refs/heads/{branch}")
# [/snip]


def conditions(repo: str, environment: str = None, branch: str = None) -> dict:
    return {"StringEquals": {f"{HOST}:aud": AUDIENCE,
                             f"{HOST}:sub": sub_claim(repo, environment, branch)}}


def build_trust_policy(provider_arn: str, repo: str, environment: str = None,
                       branch: str = None) -> dict:
    return {"Version": "2012-10-17", "Statement": [{
        "Effect": "Allow", "Principal": {"Federated": provider_arn},
        "Action": "sts:AssumeRoleWithWebIdentity",
        "Condition": conditions(repo, environment, branch)}]}


def check_trust_policy(policy: dict) -> list:
    """Return the problems that would let the wrong repository (or a pull request) in."""
    problems = []
    for st in policy.get("Statement", []):
        if st.get("Action") != "sts:AssumeRoleWithWebIdentity":
            continue
        federated = st.get("Principal", {}).get("Federated", "")
        if not federated.endswith(f"oidc-provider/{HOST}"):
            problems.append("Principal is not the GitHub OIDC provider of this account")
        # [snip:check]
        cond = st.get("Condition", {})
        exact, like = cond.get("StringEquals", {}), cond.get("StringLike", {})
        if exact.get(f"{HOST}:aud") != AUDIENCE and like.get(f"{HOST}:aud") != AUDIENCE:
            problems.append(f"no condition on aud = {AUDIENCE}")
        sub = exact.get(f"{HOST}:sub") or like.get(f"{HOST}:sub")
        if not sub:
            problems.append("no condition on sub: ANY repository on GitHub could use this role")
            continue
        if isinstance(sub, list):
            problems.append("sub is a list; allow one branch or environment per role")
            continue
        head = sub.split(":ref:")[0].split(":environment:")[0]
        if "*" in sub:
            problems.append("sub has a wildcard: pull requests and other branches could deploy")
        # [/snip]
        if not re.fullmatch(r"repo:[A-Za-z0-9-]+/[A-Za-z0-9._-]+", head):
            if "*" not in head:
                problems.append(f"sub {sub!r} does not name one exact repository")
            else:
                problems.append(f"sub {sub!r} does not name one exact repository (wildcard)")
        elif ":ref:" not in sub and ":environment:" not in sub:
            problems.append("sub names the repository but not a branch or environment")
        elif ":ref:refs/pull" in sub or sub.endswith("pull_request"):
            problems.append("sub allows pull requests to use the role")
    return problems
