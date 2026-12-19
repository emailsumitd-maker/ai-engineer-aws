"""CDK entry point for the guardrail (Chapter 37). From the infra folder:
   $env:PYTHONPATH = "D:\\Learn\\Dhyan\\ai-engineer\\src"
   npx cdk deploy AieGuardrail --app "python app_guardrail.py" --profile default
"""
import os
import sys
from pathlib import Path

import aws_cdk as cdk

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from stacks.guardrail_stack import GuardrailStack  # noqa: E402

app = cdk.App()
env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("AWS_REGION") or os.getenv("CDK_DEFAULT_REGION"),
)
GuardrailStack(app, "AieGuardrail", env=env)
cdk.Tags.of(app).add("course", "ai-eng")
app.synth()
