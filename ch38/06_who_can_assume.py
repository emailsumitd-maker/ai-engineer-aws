"""Which GitHub job can become which role? Runs offline.

GitHub puts a `sub` claim in the token of every job. AWS compares it with the role's condition
(StringEquals means the two strings must be identical). This script lists the `sub` of six
situations and tests each against the deploy role (environment: production) and the eval role
(environment: evaluation).
"""
from aie.trust_policy import sub_claim

REPO = "your-name/ai-engineer"
ROLES = {"deploy role": sub_claim(REPO, environment="production"),
         "eval role": sub_claim(REPO, environment="evaluation")}

SITUATIONS = [
    ("pull request, job `test`", f"repo:{REPO}:pull_request"),
    ("push to main, job `test` (no environment)", sub_claim(REPO, branch="main")),
    ("job `live-eval` (environment: evaluation)", sub_claim(REPO, environment="evaluation")),
    ("job `deploy` (environment: production)", sub_claim(REPO, environment="production")),
    ("a fork's job that names `production`", "repo:someone-else/ai-engineer:environment:production"),
    ("same repo, a typo in the environment", sub_claim(REPO, environment="Production")),
]

print(f"{'situation':<44} {'deploy role':<12} eval role")
for label, sub in SITUATIONS:
    row = ["yes" if sub == wanted else "no" for wanted in ROLES.values()]
    print(f"{label:<44} {row[0]:<12} {row[1]}")
print("\nThe sub of the last row:", SITUATIONS[-1][1])
