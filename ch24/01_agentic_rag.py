"""An agent that searches the notes, answers with citations, and is checked afterwards.

Needs Bedrock. Cost: a few model calls per question, about 7 questions;
raise MAX_MODEL_CALLS to at least 60 in .env first.
"""
import sys

import yaml
from langchain.agents import create_agent
from langchain.agents.structured_output import ToolStrategy

from aie import config
from aie.agent_eval import describe, pass_rate
from aie.guard import BUDGET
from aie.lc_rag import make_search_tool
from aie.models import chat
from aie.prompts import load_prompt
from aie.rag_answer import Answer, check_citations, scan_for_injection, score_case
from aie.ragkit import build

ROLE = sys.argv[1] if len(sys.argv) > 1 else "analyst"     # try guest, analyst, lead
chunks, vec, kw = build(size=400, overlap=60)              # use the Bedrock embedder for real
cases = yaml.safe_load((config.DATA_DIR / "eval" / "rag_answer_cases.yaml").read_text())

results = {key: [] for key in ("retrieved", "cited_right", "citations_valid",
                               "abstained_correctly")}
# [snip:loop]
for case in cases:
    search_tool, retrieved = make_search_tool(vec, kw, ROLE)
    agent = create_agent(chat("smart"), [search_tool],
                         system_prompt=load_prompt("rag_answer"),
                         response_format=ToolStrategy(Answer))
    out = agent.invoke({"messages": [{"role": "user", "content": case["question"]}]},
                       config={"recursion_limit": 12})
    answer = out["structured_response"]
    flags = [c.id for c in retrieved if scan_for_injection(c.text)]
    score = score_case(answer, case, retrieved)
    for key, ok in score.items():
        results[key].append(ok)
    print(f"\nQ: {case['question']}")
    print(f"   retrieved {[c.id for c in retrieved]}  injection-like passages: {flags}")
    print(f"   cannot_answer={answer.cannot_answer} "
          f"problems={check_citations(answer, retrieved)}")
    for cl in answer.claims:
# [/snip]
        print(f"   - {cl.text}  {cl.sources}")

print(f"\nrole={ROLE}")
for key, values in results.items():
    print(f"{key:<20}", describe(pass_rate(values)))
print(BUDGET.summary())
