"""The guardrail as code, built from src/aie/guardrail_spec.py.

Uses the L1 (CloudFormation-level) classes of aws_cdk.aws_bedrock. Property names follow the
AWS::Bedrock::Guardrail reference. A numbered version is created too, because a deployed
service should use a fixed version, not the editable DRAFT.
"""
import aws_cdk as cdk
from aws_cdk import aws_bedrock as bedrock
from constructs import Construct

from aie.guardrail_spec import SPEC, validate_spec


class GuardrailStack(cdk.Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)
        problems = validate_spec(SPEC)
        if problems:                                       # fail on your computer, not in AWS
            raise ValueError("guardrail spec is invalid: " + "; ".join(problems))
        G = bedrock.CfnGuardrail

        # [snip:resource]
        guardrail = bedrock.CfnGuardrail(
            self, "Guardrail",
            name=SPEC["name"],
            description=SPEC["description"],
            blocked_input_messaging=SPEC["blocked_input_message"],
            blocked_outputs_messaging=SPEC["blocked_output_message"],
            content_policy_config=G.ContentPolicyConfigProperty(filters_config=[
                G.ContentFilterConfigProperty(type=f["type"], input_strength=f["input"],
                                              output_strength=f["output"])
                for f in SPEC["content_filters"]]),
            sensitive_information_policy_config=G.SensitiveInformationPolicyConfigProperty(
                pii_entities_config=[G.PiiEntityConfigProperty(type=p["type"], action=p["action"])
                                     for p in SPEC["pii"]]),
            topic_policy_config=G.TopicPolicyConfigProperty(topics_config=[
                G.TopicConfigProperty(name=t["name"], definition=t["definition"],
                                      examples=t["examples"], type="DENY")
                for t in SPEC["topics"]]),
            word_policy_config=G.WordPolicyConfigProperty(
                words_config=[G.WordConfigProperty(text=w) for w in SPEC["words"]]),
        # [/snip]
        )
        version = bedrock.CfnGuardrailVersion(
            self, "Version", guardrail_identifier=guardrail.attr_guardrail_id,
            description="first numbered version")
        cdk.CfnOutput(self, "GuardrailId", value=guardrail.attr_guardrail_id)
        cdk.CfnOutput(self, "GuardrailVersion", value=version.attr_version)
