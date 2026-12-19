"""Prove the setup works. Usage: uv run python scripts/check_env.py [--call]"""
import platform
import sys
from importlib import metadata

import boto3

from aie import config
from aie.guard import BUDGET

PACKAGES = ["langchain", "langchain-aws", "langgraph", "boto3", "pydantic", "python-dotenv"]


def line(ok: bool, text: str) -> None:
    print(("[ ok ] " if ok else "[FAIL] ") + text)


def main(do_call: bool) -> int:
    failures = 0
    line(True, f"Python {platform.python_version()} on {platform.system()}")
    for name in PACKAGES:
        try:
            line(True, f"{name} {metadata.version(name)}")
        except metadata.PackageNotFoundError:
            line(False, f"{name} is not installed (run: uv sync)")
            failures += 1

    session = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)
    try:
        ident = session.client("sts").get_caller_identity()
        who = ident["Arn"].split(":")[-1]
        line(True, f"AWS account ending {ident['Account'][-4:]}, identity {who}")
    except Exception as err:  # noqa: BLE001 - we want the message, whatever the type
        line(False, f"AWS sign-in failed: {err}")
        return 1

    try:
        n = len(session.client("bedrock").list_foundation_models()["modelSummaries"])
        line(True, f"Bedrock reachable in {config.AWS_REGION}: {n} models listed")
    except Exception as err:  # noqa: BLE001
        line(False, f"Bedrock list failed: {err}")
        failures += 1

    for tier in ("fast", "smart", "embed"):
        try:
            line(True, f"MODEL_{tier.upper()} = {config.model_id(tier)}")
        except RuntimeError as err:
            line(False, str(err))
            failures += 1

    if do_call and config.MODEL_FAST:
        runtime = session.client("bedrock-runtime")
        BUDGET.before_call()
        reply = runtime.converse(
            modelId=config.MODEL_FAST,
            messages=[{"role": "user", "content": [{"text": "Reply with one word: ready"}]}],
            inferenceConfig={"maxTokens": 20, "temperature": 0},
        )
        use = reply["usage"]
        BUDGET.after_call(use["inputTokens"], use["outputTokens"], "check_env")
        text = reply["output"]["message"]["content"][0]["text"].strip()
        line(True, f"Model replied: {text!r}")
        line(True, BUDGET.summary())
    elif do_call:
        line(False, "Set MODEL_FAST in .env before using --call")
        failures += 1

    print("\nAll good." if not failures else f"\n{failures} problem(s). See Appendix C.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main("--call" in sys.argv))
