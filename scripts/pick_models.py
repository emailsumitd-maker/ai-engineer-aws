"""List the Bedrock models you can use and suggest values for .env."""
import boto3

from aie import config

TEXT_HINTS = ("haiku", "sonnet", "opus", "nova", "llama", "mistral")
EMBED_HINTS = ("embed",)


def main() -> None:
    session = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)
    bedrock = session.client("bedrock")

    print(f"Region: {config.AWS_REGION}   Profile: {config.AWS_PROFILE}\n")

    print("== Text models (on-demand IDs) ==")
    models = bedrock.list_foundation_models(byOutputModality="TEXT")["modelSummaries"]
    for m in sorted(models, key=lambda x: x["modelId"]):
        if m.get("modelLifecycle", {}).get("status") != "ACTIVE":
            continue
        if any(h in m["modelId"].lower() for h in TEXT_HINTS):
            kinds = ",".join(m.get("inferenceTypesSupported", []))
            print(f"  {m['modelId']:<58} {kinds}")

    print("\n== Inference profiles (use these IDs when a model needs a profile) ==")
    token = None
    while True:
        kwargs = {"maxResults": 100}
        if token:
            kwargs["nextToken"] = token
        page = bedrock.list_inference_profiles(**kwargs)
        for p in page["inferenceProfileSummaries"]:
            if p.get("status") == "ACTIVE" and any(
                h in p["inferenceProfileId"].lower() for h in TEXT_HINTS
            ):
                print(f"  {p['inferenceProfileId']:<58} {p.get('type', '')}")
        token = page.get("nextToken")
        if not token:
            break

    print("\n== Embedding models ==")
    emb = bedrock.list_foundation_models(byOutputModality="EMBEDDING")["modelSummaries"]
    for m in sorted(emb, key=lambda x: x["modelId"]):
        print(f"  {m['modelId']}")

    print("\nNext: copy one ID per line into .env as MODEL_FAST, MODEL_SMART and MODEL_EMBED.")
    print("FAST = cheapest model that follows instructions.")
    print("SMART = the strongest model you are willing to pay for.")


if __name__ == "__main__":
    main()
