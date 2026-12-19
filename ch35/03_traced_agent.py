"""Run the CVE agent and write a span file for it. Needs Bedrock.

Cost: one agent run, about two or three model calls with the fast model.
Afterwards:  SPANS=out/ch27_spans.jsonl uv run python ch35/02_report.py
"""
from langchain.agents import create_agent

from aie import config
from aie.lc_tools import epss_lookup, kev_lookup
from aie.lc_trace import SpanHandler
from aie.models import chat
from aie.obs import Tracer

tracer = Tracer()
agent = create_agent(chat("fast"), [kev_lookup, epss_lookup],
                     system_prompt="You triage one CVE using the tools. Be brief.")
handler = SpanHandler(tracer, model_name=config.model_id("fast"))

with tracer.span("run", cve_id="CVE-2099-0001"):
    answer = agent.invoke(
        {"messages": [{"role": "user", "content": "Triage CVE-2099-0001."}]},
        {"callbacks": [handler], "recursion_limit": 10},
    )
print(answer["messages"][-1].content)

tracer.dump("out/ch27_spans.jsonl")
print(f"wrote {len(tracer.spans)} spans to out/ch27_spans.jsonl")
