"""List the Bedrock models that can be fine-tuned in your Region. Read-only; free.

    uv run python ch40/05_list_tunable_models.py
Uses list_foundation_models with byCustomizationType="FINE_TUNING", which returns only the models
you can train, not the longer list you can call.
"""
import boto3

from aie import config

bedrock = boto3.client("bedrock", region_name=config.AWS_REGION)
models = bedrock.list_foundation_models(byCustomizationType="FINE_TUNING")["modelSummaries"]
print(f"Region {config.AWS_REGION}: {len(models)} model(s) can be fine-tuned on Bedrock")
for m in sorted(models, key=lambda m: m["modelId"]):
    print(f"  {m['modelId']:<50} {m.get('providerName', '')}")
if not models:
    print("None here. Try a Region from the Bedrock documentation's fine-tuning table.")
