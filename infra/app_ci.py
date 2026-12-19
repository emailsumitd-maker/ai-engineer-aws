"""CDK entry point for the pipeline's sign-in roles (Chapter 38). From the infra folder:
   $env:PYTHONPATH = "D:\\Learn\\Dhyan\\ai-engineer\\src"
   npx cdk deploy AieCi --app "python app_ci.py" --profile default -c repo=YOUR-NAME/ai-engineer
If your account already has the GitHub provider, also pass its ARN:
   -c github_provider_arn=arn:aws:iam::<account>:oidc-provider/<host of GitHub's token URL>
"""
import os
import sys
from pathlib import Path

import aws_cdk as cdk

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from stacks.ci_role_stack import CiRoleStack  # noqa: E402

app = cdk.App()
repo = app.node.try_get_context("repo")
if not repo:
    raise SystemExit("pass your repository: -c repo=OWNER/REPO")
env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("AWS_REGION") or os.getenv("CDK_DEFAULT_REGION"),
)
CiRoleStack(app, "AieCi", repo=repo, env=env)
cdk.Tags.of(app).add("course", "ai-eng")
app.synth()
