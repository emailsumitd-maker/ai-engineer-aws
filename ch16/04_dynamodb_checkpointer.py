"""Run 1 starts a conversation. Run 2, a NEW process, continues it from DynamoDB."""
import sys

from langchain.agents import create_agent
from langgraph_checkpoint_aws import DynamoDBSaver

from aie import config
from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt

# [snip:saver]
saver = DynamoDBSaver(
    table_name="aie-checkpoints",
    region_name=config.AWS_REGION,
    ttl_seconds=24 * 3600,              # old threads expire after a day
    enable_checkpoint_compression=True,
)
agent = create_agent(chat("smart"), CVE_TOOLS, system_prompt=load_prompt("analyst_system"),
                     checkpointer=saver)
# [/snip]
thread = {"configurable": {"thread_id": "durable-demo"}}

question = " ".join(sys.argv[1:]) or "Triage CVE-2099-0001."
result = agent.invoke({"messages": [{"role": "user", "content": question}]}, thread)
print(result["messages"][-1].text)
print(f"\n({len(result['messages'])} messages saved under thread 'durable-demo')")
