"""Dashboard, alarms and saved queries for the API.

The API prints one JSON line per event and one EMF line per metric (obs.py). CloudWatch turns
the EMF lines into metrics in the namespace AIE/Agent, dimension Service=api, so no agent and
no extra permissions are needed. This stack only READS those metrics and the log group.
Pass the API's log group name (Chapter 34 created it with the ECS service).
"""
import aws_cdk as cdk
from aws_cdk import aws_cloudwatch as cw
from aws_cdk import aws_cloudwatch_actions as actions
from aws_cdk import aws_logs as logs
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sns_subscriptions as subs
from constructs import Construct

from aie.insights_queries import QUERIES

NAMESPACE, DIMS = "AIE/Agent", {"Service": "api"}


def metric(name: str, statistic: str = "Sum", **kw) -> cw.Metric:
    return cw.Metric(namespace=NAMESPACE, metric_name=name, dimensions_map=DIMS,
                     statistic=statistic, period=cdk.Duration.minutes(5), **kw)


class ObsStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, *, log_group: str, email: str,
                 **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        topic = sns.Topic(self, "Alerts")
        topic.add_subscription(subs.EmailSubscription(email))      # you must confirm the e-mail

        # [snip:board]
        errors = cw.MathExpression(
            expression="100 * e / IF(f > 0, f, 1)", period=cdk.Duration.minutes(5),
            using_metrics={"e": metric("RunErrors"), "f": metric("RunsFinished")},
            label="error rate %")
        board = cw.Dashboard(self, "Board", dashboard_name="aie-agent")
        board.add_widgets(
            cw.GraphWidget(title="Runs", left=[metric("RunsStarted"), metric("RunsFinished"),
                                               metric("RunsRejected")], width=12),
            cw.GraphWidget(title="Error rate %", left=[errors], width=12),
            cw.GraphWidget(title="Run time (ms), p50 and p95",
                           left=[metric("RunDurationMs", "p50"), metric("RunDurationMs", "p95")],
                           width=12),
            cw.GraphWidget(title="Approvals and rejections",
                           left=[metric("Approvals"), metric("Rejections")], width=12),
        # [/snip]
        )

        # [snip:alarm]
        slow = cw.Alarm(self, "SlowRuns", metric=metric("RunDurationMs", "p95"),
                        threshold=120_000, evaluation_periods=3, datapoints_to_alarm=2,
                        comparison_operator=cw.ComparisonOperator.GREATER_THAN_THRESHOLD,
                        treat_missing_data=cw.TreatMissingData.NOT_BREACHING,
                        alarm_description="p95 run time above 2 minutes for 10 of 15 minutes")
        # [/snip]
        failing = cw.Alarm(self, "ErrorRate", metric=errors, threshold=5, evaluation_periods=3,
                           datapoints_to_alarm=2,
                           comparison_operator=cw.ComparisonOperator.GREATER_THAN_THRESHOLD,
                           treat_missing_data=cw.TreatMissingData.NOT_BREACHING,
                           alarm_description="more than 5% of finished runs failed")
        # [snip:alarm_flood]
        flood = cw.Alarm(self, "Flood", metric=metric("RunsStarted"), threshold=200,
                         evaluation_periods=1,
                         comparison_operator=cw.ComparisonOperator.GREATER_THAN_THRESHOLD,
                         treat_missing_data=cw.TreatMissingData.NOT_BREACHING,
                         alarm_description="more than 200 runs in 5 minutes: a loop or an attack")
        # [/snip]
        for alarm in (slow, failing, flood):
            alarm.add_alarm_action(actions.SnsAction(topic))

        for name, query in QUERIES.items():
            logs.CfnQueryDefinition(self, name.replace(" ", ""), name=name, query_string=query,
                                    log_group_names=[log_group])
        cdk.CfnOutput(self, "Dashboard", value="aie-agent")
