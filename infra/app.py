"""CDK entry point. Every stack in the course is added here."""
import os

import aws_cdk as cdk

from stacks.base_stack import BaseStack

app = cdk.App()
env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("AWS_REGION") or os.getenv("CDK_DEFAULT_REGION"),
)

BaseStack(app, "AieBase", env=env)

# One line tags every resource in every stack, so you can find and delete them later.
cdk.Tags.of(app).add("course", "ai-eng")

app.synth()
