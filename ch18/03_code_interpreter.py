"""The agent analyses the KEV file by writing and running Python inside an AWS sandbox."""
import os

from bedrock_agentcore.tools.code_interpreter_client import CodeInterpreter
from deepagents import create_deep_agent
from langchain_agentcore_codeinterpreter import AgentCoreSandbox

from aie import config
from aie.data import data_dir
from aie.guard import BUDGET
from aie.models import chat

REGION = os.getenv("AGENTCORE_REGION", config.AWS_REGION)
kev_file = data_dir("auto") / "kev.json"

# [snip:sandbox]
interpreter = CodeInterpreter(region=REGION)
interpreter.start()                                   # a fresh sandbox; billed while it runs
try:
    backend = AgentCoreSandbox(interpreter=interpreter)
    backend.upload_files([("kev.json", kev_file.read_bytes())])   # documented upload call

    agent = create_deep_agent(
        model=chat("smart"),
        backend=backend,
        system_prompt=(
            "You are a data analyst with a Python sandbox. The file kev.json is a CISA KEV "
            "catalogue (key 'vulnerabilities'). Write and run code to answer; show the numbers "
            "the code printed, never numbers you did not compute."
        ),
    )
    result = agent.invoke({"messages": [{"role": "user", "content": (
        "How many entries are there per vendorProject, and how many have "
        "knownRansomwareCampaignUse equal to 'Known'? Give a small table."
    )}]})
    print(result["messages"][-1].text)
finally:
    interpreter.stop()                                # always end the session
    print("\n" + BUDGET.summary())
# [/snip]
