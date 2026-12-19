"""The API on AWS: Cognito sign-in, a VPC, a load balancer and a Fargate service.

Written against the AWS CDK v2 Python API.

Pieces:
  Cognito user pool + app client + an "approvers" group      who may call the API
  VPC (2 zones, 1 NAT gateway)                                 where the containers live
  ECS cluster + Fargate service behind an Application LB       the API itself
  task role with Bedrock invoke only                           what the container may do in AWS
Everything is tagged course=ai-eng and set to be deleted with the stack.
"""
from pathlib import Path

import aws_cdk as cdk
from aws_cdk import aws_cognito as cognito
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_ecs as ecs
from aws_cdk import aws_ecs_patterns as patterns
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
from constructs import Construct

ROOT = Path(__file__).resolve().parents[2]            # the project folder (has deploy/)


class ApiStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, *, origins: list, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ---- who may sign in -----------------------------------------------------------
        # [snip:pool]
        pool = cognito.UserPool(
            self, "Users",
            self_sign_up_enabled=False,                       # an admin creates every user
            sign_in_aliases=cognito.SignInAliases(username=True, email=True),
            password_policy=cognito.PasswordPolicy(min_length=12, require_digits=True,
                                                   require_symbols=True),
            mfa=cognito.Mfa.OFF,                              # lab only; use OPTIONAL/REQUIRED
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )
        # [/snip]
        # Browser sign-in (a web app, Chapter 43): the page may come back to these addresses only.
        # A deployed web app's address can be added with:  -c web_origin=https://your-app.example
        callback_urls = ["http://localhost:8501/"]
        web_origin = self.node.try_get_context("web_origin")
        if web_origin:
            callback_urls.append(web_origin.rstrip("/") + "/")
        # [snip:client]
        client = pool.add_client(
            "WebApp",
            generate_secret=False,                            # a browser cannot keep a secret
            auth_flows=cognito.AuthFlow(user_password=True),  # lab: lets a script sign in
            o_auth=cognito.OAuthSettings(
                flows=cognito.OAuthFlows(authorization_code_grant=True),
                scopes=[cognito.OAuthScope.OPENID],
                callback_urls=callback_urls,
                logout_urls=callback_urls,
            ),
            access_token_validity=cdk.Duration.minutes(30),   # short: revocation is not checked
            id_token_validity=cdk.Duration.minutes(30),
            refresh_token_validity=cdk.Duration.days(1),
            prevent_user_existence_errors=True,
        # [/snip]
        )
        prefix = self.node.try_get_context("domain_prefix")
        if prefix:                                            # -c domain_prefix=aie-yourname-123
            pool.add_domain("SignIn", cognito_domain=cognito.CognitoDomainOptions(
                domain_prefix=prefix))                        # unique in the Region
            cdk.CfnOutput(self, "CognitoDomain",
                          value=f"https://{prefix}.auth.{self.region}.amazoncognito.com")
        cognito.CfnUserPoolGroup(self, "Approvers", user_pool_id=pool.user_pool_id,
                                 group_name="approvers")

        # ---- where it runs -------------------------------------------------------------
        vpc = ec2.Vpc(self, "Vpc", max_azs=2, nat_gateways=1)
        cluster = ecs.Cluster(self, "Cluster", vpc=vpc)
        # [snip:role]
        task_role = iam.Role(self, "TaskRole",
                             assumed_by=iam.ServicePrincipal("ecs-tasks.amazonaws.com"))
        task_role.add_to_policy(iam.PolicyStatement(
            actions=["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
            resources=["arn:aws:bedrock:*::foundation-model/*",
                       f"arn:aws:bedrock:*:{self.account}:inference-profile/*"],
        # [/snip]
        ))

        image = ecs.ContainerImage.from_asset(str(ROOT), file="deploy/Dockerfile")
        service = patterns.ApplicationLoadBalancedFargateService(
            self, "Api",
            cluster=cluster,
            cpu=256,
            memory_limit_mib=512,
            desired_count=1,                 # the offline runner keeps its state in memory
            task_image_options=patterns.ApplicationLoadBalancedTaskImageOptions(
                image=image,
                container_port=8080,
                task_role=task_role,
                # [snip:env]
                environment={
                    "COGNITO_REGION": self.region,
                    "COGNITO_POOL_ID": pool.user_pool_id,
                    "COGNITO_CLIENT_ID": client.user_pool_client_id,
                    "ALLOWED_ORIGINS": ",".join(origins),
                    "RUNNER": "offline",
                # [/snip]
                },
                log_driver=ecs.LogDrivers.aws_logs(stream_prefix="api",
                                                   log_retention=logs.RetentionDays.ONE_WEEK),
            ),
            # [snip:front]
            public_load_balancer=True,
            idle_timeout=cdk.Duration.seconds(300),           # longer than any quiet SSE gap
            health_check_grace_period=cdk.Duration.seconds(60),
            circuit_breaker=ecs.DeploymentCircuitBreaker(rollback=True),
            # [/snip]
        )
        service.target_group.configure_health_check(path="/health", healthy_http_codes="200")

        dns = service.load_balancer.load_balancer_dns_name
        cdk.CfnOutput(self, "ApiUrl", value=f"http://{dns}")
        cdk.CfnOutput(self, "PoolId", value=pool.user_pool_id)
        cdk.CfnOutput(self, "ClientId", value=client.user_pool_client_id)
