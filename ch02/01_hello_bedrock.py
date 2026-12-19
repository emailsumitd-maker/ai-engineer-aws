"""The smallest possible Bedrock call, with no framework at all."""
import boto3

from aie import config
from aie.guard import BUDGET

session = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)
# [snip:converse]
runtime = session.client("bedrock-runtime")

question = "In two sentences: what is a CVE, and why do security teams not fix them all at once?"

BUDGET.before_call()
reply = runtime.converse(
    modelId=config.model_id("fast"),
    system=[{"text": "You are a concise security teacher."}],
    messages=[{"role": "user", "content": [{"text": question}]}],
    inferenceConfig={"maxTokens": 200, "temperature": 0.2},
)
usage = reply["usage"]
BUDGET.after_call(usage["inputTokens"], usage["outputTokens"], "hello")

print(reply["output"]["message"]["content"][0]["text"])
print("stop reason:", reply["stopReason"])
# [/snip]
print(BUDGET.summary())
