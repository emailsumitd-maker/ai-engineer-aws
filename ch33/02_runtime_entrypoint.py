"""The thin file AgentCore Runtime runs. Needs the `bedrock-agentcore` package and Bedrock.

Local test:   agentcore dev          Deploy:   agentcore deploy
Everything that can be tested without AWS lives in aie/agentcore_handler.py.
"""
from bedrock_agentcore import BedrockAgentCoreApp
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from aie.agentcore_handler import make_invoke
from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt

# [snip:entry]
app = BedrockAgentCoreApp()
agent = create_agent(chat("smart"), CVE_TOOLS, system_prompt=load_prompt("analyst_system"),
                     checkpointer=InMemorySaver())      # per-session history, in memory only


def run_agent(prompt: str, session_id: str) -> str:
    config = {"configurable": {"thread_id": session_id}}
    result = agent.invoke({"messages": [{"role": "user", "content": prompt}]}, config)
    return result["messages"][-1].text


app.entrypoint(make_invoke(run_agent))          # same as the @app.entrypoint decorator

if __name__ == "__main__":
    app.run()
# [/snip]
