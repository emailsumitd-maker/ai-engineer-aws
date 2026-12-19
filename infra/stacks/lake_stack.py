"""Data lake bucket + a Lambda that refreshes the public feeds every day."""
from pathlib import Path

import aws_cdk as cdk
from aws_cdk import aws_events as events
from aws_cdk import aws_events_targets as targets
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_s3 as s3
from constructs import Construct

CODE = Path(__file__).resolve().parents[2] / "src" / "aie"      # ingest.py + ingest_lambda.py


class LakeStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # [snip:bucket]
        self.bucket = s3.Bucket(
            self, "Lake",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            versioned=False,
            removal_policy=cdk.RemovalPolicy.DESTROY,       # course lab: delete with the stack
            auto_delete_objects=True,
            lifecycle_rules=[s3.LifecycleRule(expiration=cdk.Duration.days(90))],
        )
        # [/snip]
        # [snip:fn]
        fn = lambda_.Function(
            self, "Ingest",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="ingest_lambda.handler",
            code=lambda_.Code.from_asset(str(CODE), exclude=["__pycache__", "*.pyc"]),
            timeout=cdk.Duration.minutes(5),
            memory_size=1024,
            environment={"LAKE_BUCKET": self.bucket.bucket_name},
        )
        self.bucket.grant_read_write(fn)                    # least privilege: this bucket only
        events.Rule(self, "Daily",
                    schedule=events.Schedule.cron(minute="17", hour="5"),   # 05:17 UTC
                    targets=[targets.LambdaFunction(fn)])
        # [/snip]
        cdk.CfnOutput(self, "LakeBucket", value=self.bucket.bucket_name)
        cdk.CfnOutput(self, "IngestFunction", value=fn.function_name)
