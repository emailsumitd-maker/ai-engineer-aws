"""CDK entry point for the data lake only (Chapter 27). Use it with:
   npx cdk deploy AieLake --app "python app_lake.py" --profile default
"""
import os

import aws_cdk as cdk

from stacks.lake_stack import LakeStack

app = cdk.App()
env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("AWS_REGION") or os.getenv("CDK_DEFAULT_REGION"),
)
LakeStack(app, "AieLake", env=env)
cdk.Tags.of(app).add("course", "ai-eng")
app.synth()
