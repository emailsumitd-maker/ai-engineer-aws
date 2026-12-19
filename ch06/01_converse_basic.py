"""The smallest useful Bedrock call, printed in full so you can see every part."""
import json

from aie import aws, config

runtime = aws.client("bedrock-runtime")

# [snip:call]
reply = runtime.converse(
    modelId=config.model_id("fast"),
    system=[{"text": "You are a concise security analyst."}],
    messages=[
        {
            "role": "user",
            "content": [{"text": "In two sentences, what is a CVE and what is KEV?"}],
        }
    ],
    inferenceConfig={"maxTokens": 300, "temperature": 0.2},
)

message = reply["output"]["message"]
print("role         :", message["role"])
print("block types  :", [list(b.keys())[0] for b in message["content"]])
print("stop reason  :", reply["stopReason"])
print("usage        :", reply["usage"])
# [/snip]
print("latency (ms) :", reply["metrics"]["latencyMs"])
print()
print(message["content"][0]["text"])
print("\nfull reply, trimmed:")
print(json.dumps({k: reply[k] for k in ("stopReason", "usage", "metrics")}, indent=2))
