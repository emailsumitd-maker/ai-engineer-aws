"""One question, three phrasings, fused. The rewriting step needs a model.

Cost: one small model call per question for the rewrites.
"""
from pydantic import BaseModel, Field

from aie.guard import BUDGET
from aie.models import chat
from aie.ragkit import build, evaluate, load_cases
from aie.rerank import multi_query
from aie.retrieval import hybrid_search


# [snip:rewrite]
class Rewrites(BaseModel):
    queries: list[str] = Field(description="3 different ways to phrase the question, using "
                               "different words an author of the answer might have used")


chunks, vec, kw = build()
rewriter = chat("fast").with_structured_output(Rewrites)


def expanded(question: str) -> list:
    alts = rewriter.invoke(f"Rewrite this security question 3 ways:\n{question}").queries
    return multi_query(lambda q: hybrid_search(vec, kw, q, k=8), [question, *alts], k=8)
# [/snip]


cases = [c for c in load_cases() if c["kind"] == "paraphrase"]
base = evaluate(lambda q: hybrid_search(vec, kw, q, k=8), cases, 3)
better = evaluate(expanded, cases, 3)
print(f"single query : recall@3={base['recall']:.2f} MRR={base['mrr']:.2f}")
print(f"3 rewrites   : recall@3={better['recall']:.2f} MRR={better['mrr']:.2f}")
print(BUDGET.summary())
