"""CDK entry point for dashboard + alarms (Chapter 35). From the infra folder:
   $env:LOG_GROUP = "<the API's log group>"; $env:ALERT_EMAIL = "you@example.org"
   npx cdk deploy AieObs --app "python app_obs.py" --profile default
Needs src/ on the path so the saved queries can be imported (see PYTHONPATH below).
"""
import os
import sys
from pathlib import Path

import aws_cdk as cdk

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from stacks.obs_stack import ObsStack  # noqa: E402

app = cdk.App()
env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("AWS_REGION") or os.getenv("CDK_DEFAULT_REGION"),
)
ObsStack(app, "AieObs", log_group=os.environ["LOG_GROUP"],
         email=os.environ["ALERT_EMAIL"], env=env)
cdk.Tags.of(app).add("course", "ai-eng")
app.synth()
