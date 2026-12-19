"""AWS Lambda entry point: download the feeds into the data-lake bucket.

Triggered by an EventBridge schedule (see infra/stacks/lake_stack.py). The bucket name comes
from the LAKE_BUCKET environment variable. Raises if any feed failed, so the run shows up as
an error in CloudWatch and the Lambda Errors metric.
"""
import os

try:
    from aie.ingest import FEEDS, S3Store, http_fetch, ingest
except ImportError:                      # inside Lambda the files sit side by side
    from ingest import FEEDS, S3Store, http_fetch, ingest


# [snip:lam]
def run(store, fetch=http_fetch, feeds=FEEDS) -> dict:
    report = ingest(feeds, fetch, store)
    bad = [r for r in report if r["status"] in ("failed", "invalid")]
    if bad:
        raise RuntimeError("feeds not stored: " + "; ".join(f"{r['feed']}: {r['detail']}"
                                                            for r in bad))
    return {"report": report}


def handler(event, context):
    import boto3                         # present in the Lambda runtime
    return run(S3Store(boto3.client("s3"), os.environ["LAKE_BUCKET"]))
# [/snip]
