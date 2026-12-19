"""A docs assistant: web search restricted to official docs, typed answer, citations checked.

Needs Bedrock and your own TAVILY_API_KEY in .env. About 1,000 free searches a month at the
time of writing; check the Tavily page for current terms.
"""
import sys

from langchain.agents import create_agent
from langchain.agents.middleware import ModelCallLimitMiddleware, ToolCallLimitMiddleware
from langchain.agents.structured_output import ToolStrategy

from aie.guard import BUDGET
from aie.models import chat
from aie.prompts import load_prompt
from aie.websearch import SearchAnswer, check_citations, make_search_tool

# [snip:agent]
seen_urls: list = []                       # filled by the tool: every URL it returned
agent = create_agent(
    model=chat("smart"),
    tools=[make_search_tool(seen=seen_urls)],
    system_prompt=load_prompt("docs_assistant"),
    response_format=ToolStrategy(SearchAnswer, handle_errors=True),
    middleware=[ModelCallLimitMiddleware(run_limit=6), ToolCallLimitMiddleware(run_limit=4)],
)
# [/snip]

question = " ".join(sys.argv[1:]) or "Which block types can a Bedrock Converse message hold?"
# [snip:check]
result = agent.invoke({"messages": [{"role": "user", "content": question}]})
answer: SearchAnswer = result["structured_response"]
print(answer.answer)
print("sources :", answer.sources)
print("problems:", check_citations(answer, seen_urls) or "none")
# [/snip]
print(BUDGET.summary())
