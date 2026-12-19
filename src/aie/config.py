"""Central settings. Every chapter imports from here; nothing else reads .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

AWS_PROFILE = os.getenv("AWS_PROFILE", "default")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
# boto3 and the AWS CLI both read these two variables, so set them for every library.
os.environ["AWS_PROFILE"] = AWS_PROFILE
os.environ["AWS_DEFAULT_REGION"] = AWS_REGION

MODEL_FAST = os.getenv("MODEL_FAST", "").strip()
MODEL_SMART = os.getenv("MODEL_SMART", "").strip()
MODEL_EMBED = os.getenv("MODEL_EMBED", "").strip()

DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"
DATA_DIR.mkdir(exist_ok=True)
OUT_DIR.mkdir(exist_ok=True)

MAX_MODEL_CALLS = int(os.getenv("MAX_MODEL_CALLS", "40"))
MAX_TOTAL_TOKENS = int(os.getenv("MAX_TOTAL_TOKENS", "200000"))


def _price(name: str):
    raw = os.getenv(name, "").strip()
    return float(raw) if raw else None


PRICE_IN_PER_1K = _price("PRICE_IN_PER_1K")
PRICE_OUT_PER_1K = _price("PRICE_OUT_PER_1K")


# [snip:tier]
def model_id(tier: str = "fast") -> str:
    """Return the Bedrock model ID for a tier ('fast', 'smart' or 'embed')."""
    value = {"fast": MODEL_FAST, "smart": MODEL_SMART, "embed": MODEL_EMBED}[tier]
    if not value:
        raise RuntimeError(
            f"MODEL_{tier.upper()} is empty in .env. "
            "Run: uv run python scripts/pick_models.py  and copy a suggested ID into .env"
        )
    return value
# [/snip]
