"""Build the trust policy for your deploy role and see what the checker rejects. Runs offline.

The account number below is a made-up example. The policy is plain data: nothing is sent to AWS.
"""
import json

from aie.trust_policy import HOST, build_trust_policy, check_trust_policy

PROVIDER = f"arn:aws:iam::111122223333:oidc-provider/{HOST}"     # example account number
policy = build_trust_policy(PROVIDER, "your-name/ai-engineer", environment="production")
print(json.dumps(policy["Statement"][0]["Condition"], indent=2))
print("problems:", check_trust_policy(policy) or "none")

print("\nthree dangerous versions:")
cases = {
    "no sub condition (any repository on GitHub!)": None,
    "whole repository, any branch or pull request": "repo:your-name/ai-engineer:*",
    "every repository of the owner": "repo:your-name/*",
}
for label, sub in cases.items():
    bad = json.loads(json.dumps(policy))
    cond = bad["Statement"][0]["Condition"]["StringEquals"]
    if sub is None:
        cond.pop(f"{HOST}:sub")
    else:
        cond[f"{HOST}:sub"] = sub
    print(f"  {label}")
    for problem in check_trust_policy(bad):
        print(f"      -> {problem}")
