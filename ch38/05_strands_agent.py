"""The same triage agent in the Strands Agents SDK. Needs strands-agents + AWS.

    uv add strands-agents
    uv run python ch38/05_strands_agent.py "Should I patch CVE-2099-0001 first?"
Only the framework differs. The tools call the SAME plain functions (aie.cve_tools), the model
comes from the SAME .env, and the answer is judged by the SAME evaluation of Chapter 36.
Cost: one agent run, a few model calls.
"""
import sys

import boto3
from strands import Agent, tool
from strands.models import BedrockModel

from aie import config, cve_tools


@tool
def kev_lookup(cve_id: str) -> dict:
    """Check whether a CVE is in the CISA Known Exploited Vulnerabilities catalogue.

    Args:
        cve_id: A CVE ID such as CVE-2021-44228
    """
    return cve_tools.kev_lookup(cve_id)


@tool
def epss_lookup(cve_id: str) -> dict:
    """Get the EPSS probability (0 to 1) that a CVE is exploited in the next 30 days.

    Args:
        cve_id: A CVE ID such as CVE-2021-44228
    """
    return cve_tools.epss_lookup(cve_id)


model = BedrockModel(
    model_id=config.model_id("fast"),
    region_name=config.AWS_REGION,
    temperature=0.0,
    boto_session=boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION),
)
agent = Agent(model=model, tools=[kev_lookup, epss_lookup],
              system_prompt="You triage one CVE using the tools. Be brief.")
print(agent(" ".join(sys.argv[1:]) or "Should I patch CVE-2099-0001 first?"))
