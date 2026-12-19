"""One place that builds AWS clients with sensible retry and timeout settings."""
import boto3
from botocore.config import Config

from . import config

# [snip:retry]
# 'adaptive' retries slow down automatically when the service says "too many requests".
RETRY = Config(
    retries={"max_attempts": 8, "mode": "adaptive"},
    connect_timeout=10,
    read_timeout=120,
)


def session() -> boto3.Session:
    return boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)


def client(service: str):
    """Example: client('bedrock-runtime'), client('s3'), client('dynamodb')."""
    return session().client(service, config=RETRY)
# [/snip]
