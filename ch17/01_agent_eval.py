"""Run the typed-decision agent over each case several times; check path and answer."""
import yaml

from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy

from aie import config
from aie.agent_eval import check_trajectory, describe, pass_rate
from aie.data import dossier
from aie.decision import TriageDecision, check_decision
from aie.guard import BUDGET
from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt

REPEATS = 3
cases = yaml.safe_load((config.DATA_DIR / "eval" / "agent_cases.yaml").read_text())
agent = create_agent(chat("smart"), CVE_TOOLS, system_prompt=load_prompt("analyst_system"),
                     response_format=ToolStrategy(TriageDecision))

# [snip:loop]
path_ok, answer_ok, failures = [], [], []
for case in cases:
    evidence = dossier(case["cve"])
    for run in range(REPEATS):
        result = agent.invoke({"messages": [
            {"role": "user", "content": f"Triage {case['cve']}."}]})
        path = check_trajectory(result["messages"], required=("kev_lookup",), max_calls=6)
        answer = check_decision(result["structured_response"], evidence)
        path_ok.append(not path)
        answer_ok.append(not answer)
        if path or answer:
            failures.append((case["cve"], run, path + answer))
# [/snip]

print(f"cases={len(cases)} repeats={REPEATS} runs={len(path_ok)}")
print("path   :", describe(pass_rate(path_ok)))
print("answer :", describe(pass_rate(answer_ok)))
for f in failures:
    print("  FAIL", f)
print(BUDGET.summary())
