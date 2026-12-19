"""Let GitHub Actions deploy WITHOUT access keys.

Creates, in your account: (1) the IAM OIDC provider for GitHub (only one can exist per URL: if
your account already has one, pass its ARN as context `github_provider_arn` and none is made);
(2) a DEPLOY role that only the `production` environment of ONE repository can assume and that
may do one thing, assume CDK's own bootstrap roles; (3) an EVAL role for the `evaluation`
environment that may only call Bedrock models. The trust policies are built and checked by
aie.trust_policy, so a typo cannot silently open the role to every repository on GitHub.
"""
import aws_cdk as cdk
from aws_cdk import aws_iam as iam
from constructs import Construct

from aie.trust_policy import AUDIENCE, HOST, check_trust_policy, conditions

QUALIFIER = "hnb659fds"                  # CDK's default bootstrap qualifier; use yours if you changed it


class CiRoleStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, repo: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        arn = self.node.try_get_context("github_provider_arn")
        if not arn:
            provider = iam.CfnOIDCProvider(
                self, "GitHubOidc", url=f"https://{HOST}", client_id_list=[AUDIENCE])
            arn = provider.attr_arn

        # [snip:roles]
        def role(name: str, environment: str, description: str) -> iam.Role:
            conds = conditions(repo, environment=environment)
            problems = check_trust_policy({"Statement": [{
                "Effect": "Allow", "Action": "sts:AssumeRoleWithWebIdentity",
                "Principal": {"Federated": f"arn:aws:iam::0:oidc-provider/{HOST}"},
                "Condition": conds}]})
            if problems:
                raise ValueError("; ".join(problems))
            return iam.Role(self, name, description=description,
                            max_session_duration=cdk.Duration.hours(1),
                            assumed_by=iam.FederatedPrincipal(
                                arn, conds, "sts:AssumeRoleWithWebIdentity"))

        deploy = role("DeployRole", "production", "GitHub Actions: deploy the AIE stacks")
        deploy.add_to_policy(iam.PolicyStatement(
            actions=["sts:AssumeRole"],
            resources=[f"arn:aws:iam::{self.account}:role/cdk-{QUALIFIER}-*"]))

        evalr = role("EvalRole", "evaluation", "GitHub Actions: run the live evaluation")
        evalr.add_to_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
            resources=["arn:aws:bedrock:*::foundation-model/*",
        # [/snip]
                       f"arn:aws:bedrock:*:{self.account}:inference-profile/*"]))

        cdk.CfnOutput(self, "DeployRoleArn", value=deploy.role_arn)
        cdk.CfnOutput(self, "EvalRoleArn", value=evalr.role_arn)
