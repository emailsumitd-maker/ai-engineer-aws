"""Send the same long instructions twice and watch the second call read them from cache.

Needs Bedrock and a model that supports prompt caching. The fixed text must exceed that model's
minimum checkpoint size (512 to 4,096 tokens depending on the model), or nothing is cached.
"""
from aie import llm
from aie.costlevers import cache_report, with_cache_point
from aie.guard import BUDGET

RULES = ("You are a vulnerability triage analyst. " + "Rule: cite the evidence you use. " * 400)

for n in (1, 2):
    # [snip:cached]
    reply = llm.converse([llm.user("Is a CVSS 9.8 flaw always urgent? One sentence.")],
                         system=with_cache_point(RULES), max_tokens=100, label=f"cached {n}")
    print(n, cache_report(reply["usage"]))
    # [/snip]
print(BUDGET.summary())
