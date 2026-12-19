"""A real chain: prompt file -> Bedrock model -> text. Plus retry and fallback."""
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from aie.guard import BUDGET
from aie.models import chat
from aie.prompts import load_prompt, wrap_untrusted

SYSTEM = load_prompt("triage_b")  # rules from Chapter 7, as a file
prompt = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM + "\nAnswer in one plain sentence."),
        ("human", "{evidence}"),
    ]
)

# [snip:resilient]
fast = chat("fast")
chain = prompt | fast | StrOutputParser()

# Resilience, built in: retry on errors, fall back to another model if still failing.
safe_chain = prompt | fast.with_retry(stop_after_attempt=3).with_fallbacks([chat("smart")]) \
    | StrOutputParser()
# [/snip]

text = "CVE-2099-0003: Header parsing flaw allows denial of service in MailRelay."
print(chain.invoke({"evidence": wrap_untrusted(text)}))
print(safe_chain.invoke({"evidence": wrap_untrusted(text)}))
print(BUDGET.summary())
