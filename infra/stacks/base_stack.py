"""A small, safe first stack: one private, encrypted S3 bucket that deletes itself."""
import aws_cdk as cdk
from aws_cdk import aws_s3 as s3
from constructs import Construct


class BaseStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # [snip:bucket]
        self.bucket = s3.Bucket(
            self,
            "CourseData",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            enforce_ssl=True,
            removal_policy=cdk.RemovalPolicy.DESTROY,  # delete the bucket on destroy
            auto_delete_objects=True,                  # ... even if it holds files
            lifecycle_rules=[s3.LifecycleRule(expiration=cdk.Duration.days(30))],
        )
        cdk.CfnOutput(self, "BucketName", value=self.bucket.bucket_name)
        # [/snip]
