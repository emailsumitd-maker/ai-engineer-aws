"""CDK entry point for the API (Chapter 34). From the infra folder:
   npx cdk deploy AieApi --app "python app_api.py" --profile default
Set ALLOWED_ORIGINS (comma separated) to the web app's address, e.g. http://localhost:8501.
Docker Desktop must be running: CDK builds the image from deploy/Dockerfile and uploads it.
"""
import os

import aws_cdk as cdk

from stacks.api_stack import ApiStack

app = cdk.App()
env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("AWS_REGION") or os.getenv("CDK_DEFAULT_REGION"),
)
origins = [o for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:8501").split(",") if o]
ApiStack(app, "AieApi", origins=origins, env=env)
cdk.Tags.of(app).add("course", "ai-eng")
app.synth()
