"""The CVE agent behind the guardrail. Needs Bedrock and the guardrail.

    uv run python ch37/04_guarded_agent.py "Should I patch CVE-2099-0001 first?"
Cost: one agent run (a few model calls) plus two ApplyGuardrail calls per question.
"""
import os
import sys

from langchain.agents import create_agent

from aie import config
from aie.guard_layer import BedrockGuard, GuardedService
from aie.guardrail_spec import SPEC
from aie.lc_tools import epss_lookup, kev_lookup
from aie.models import chat

agent = create_agent(chat("fast"), [kev_lookup, epss_lookup],
                     system_prompt="You triage one CVE using the tools. Be brief.")


def ask_agent(question: str) -> str:
    out = agent.invoke({"messages": [{"role": "user", "content": question}]},
                       {"recursion_limit": 10})
    return out["messages"][-1].content


guard = BedrockGuard(os.environ["GUARDRAIL_ID"], os.environ.get("GUARDRAIL_VERSION", "DRAFT"),
                     region=config.AWS_REGION)
service = GuardedService(ask_agent, guard, SPEC["blocked_input_message"],
                         SPEC["blocked_output_message"])
result = service.run(" ".join(sys.argv[1:]) or "Should I patch CVE-2099-0001 first?")
print(result["status"], "->", result["answer"])
