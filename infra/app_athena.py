"""CDK entry point for the text-to-SQL stack (Chapter 39). From the infra folder:
   $env:PYTHONPATH = "D:\\Learn\\Dhyan\\ai-engineer\\src"
   npx cdk deploy AieAthena --app "python app_athena.py" --profile default
"""
import os
import sys
from pathlib import Path

import aws_cdk as cdk

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from stacks.athena_stack import AthenaStack  # noqa: E402

app = cdk.App()
env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("AWS_REGION") or os.getenv("CDK_DEFAULT_REGION"),
)
AthenaStack(app, "AieAthena", env=env)
cdk.Tags.of(app).add("course", "ai-eng")
app.synth()
