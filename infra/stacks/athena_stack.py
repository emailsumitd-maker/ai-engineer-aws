"""A bucket, a Glue database with three CSV tables, a guarded Athena workgroup, a read-only policy.

The column names come from aie.sqlagent.TABLES, the same description the model is shown, so the
prompt and the cloud tables cannot drift apart. Everything is removed by `cdk destroy`.
"""
import aws_cdk as cdk
from aws_cdk import aws_athena as athena
from aws_cdk import aws_glue as glue
from aws_cdk import aws_iam as iam
from aws_cdk import aws_s3 as s3
from constructs import Construct

from aie.sqlagent import TABLES

DATABASE = "aie"
WORKGROUP = "aie-text-to-sql"
SCAN_CAP_BYTES = 100 * 1024 * 1024            # a query that would scan more than this is cancelled
OUT_FORMAT = "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat"
SERDE = "org.apache.hadoop.hive.serde2.lazy.LazySimpleSerDe"
TYPES = {"finding_id": "int", "epss": "double"}      # every other column is text


def _type(column: str) -> str:
    return TYPES.get(column, "string")


class AthenaStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        bucket = s3.Bucket(
            self, "Data", encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL, enforce_ssl=True,
            removal_policy=cdk.RemovalPolicy.DESTROY, auto_delete_objects=True,
            lifecycle_rules=[s3.LifecycleRule(prefix="results/", expiration=cdk.Duration.days(7))])

        db = glue.CfnDatabase(self, "Db", catalog_id=self.account,
                              database_input=glue.CfnDatabase.DatabaseInputProperty(name=DATABASE))

        # [snip:tables]
        for name, spec in TABLES.items():
            table = glue.CfnTable(
                self, f"T{name}", catalog_id=self.account, database_name=DATABASE,
                table_input=glue.CfnTable.TableInputProperty(
                    name=name, table_type="EXTERNAL_TABLE",
                    parameters={"classification": "csv", "skip.header.line.count": "1"},
                    storage_descriptor=glue.CfnTable.StorageDescriptorProperty(
                        location=f"s3://{bucket.bucket_name}/tables/{name}/",
                        columns=[glue.CfnTable.ColumnProperty(name=c, type=_type(c))
                                 for c in spec["columns"]],
                        input_format="org.apache.hadoop.mapred.TextInputFormat",
                        output_format=OUT_FORMAT,
                        serde_info=glue.CfnTable.SerdeInfoProperty(
                            serialization_library=SERDE, parameters={"field.delim": ","}))))
            table.add_dependency(db)
        # [/snip]

        # [snip:workgroup]
        athena.CfnWorkGroup(
            self, "Wg", name=WORKGROUP, recursive_delete_option=True,
            work_group_configuration=athena.CfnWorkGroup.WorkGroupConfigurationProperty(
                bytes_scanned_cutoff_per_query=SCAN_CAP_BYTES,
                enforce_work_group_configuration=True,
                publish_cloud_watch_metrics_enabled=True,
                result_configuration=athena.CfnWorkGroup.ResultConfigurationProperty(
                    output_location=f"s3://{bucket.bucket_name}/results/",
                    encryption_configuration=athena.CfnWorkGroup.EncryptionConfigurationProperty(
                        encryption_option="SSE_S3"))))
        # [/snip]

        # [snip:policy]
        policy = iam.ManagedPolicy(self, "AgentSqlPolicy", statements=[
            iam.PolicyStatement(
                actions=["athena:StartQueryExecution", "athena:GetQueryExecution",
                         "athena:GetQueryResults", "athena:StopQueryExecution"],
                resources=[f"arn:aws:athena:{self.region}:{self.account}:workgroup/{WORKGROUP}"]),
            iam.PolicyStatement(
                actions=["glue:GetDatabase", "glue:GetTable", "glue:GetTables",
                         "glue:GetPartitions"],
                resources=[f"arn:aws:glue:{self.region}:{self.account}:catalog",
                           f"arn:aws:glue:{self.region}:{self.account}:database/{DATABASE}",
                           f"arn:aws:glue:{self.region}:{self.account}:table/{DATABASE}/*"]),
            iam.PolicyStatement(actions=["s3:GetObject"],
                                resources=[bucket.arn_for_objects("tables/*")]),
            iam.PolicyStatement(actions=["s3:ListBucket", "s3:GetBucketLocation"],
                                resources=[bucket.bucket_arn]),
            iam.PolicyStatement(actions=["s3:PutObject", "s3:GetObject"],
                                resources=[bucket.arn_for_objects("results/*")]),
        ])
        # [/snip]
        cdk.CfnOutput(self, "DataBucket", value=bucket.bucket_name)
        cdk.CfnOutput(self, "PolicyArn", value=policy.managed_policy_arn)
        cdk.CfnOutput(self, "Workgroup", value=WORKGROUP)
