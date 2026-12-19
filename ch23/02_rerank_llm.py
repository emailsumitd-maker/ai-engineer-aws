"""Re-order the top chunks with a model, then compare recall. Needs Bedrock.

Cost: one small model call per question (about 15 questions x ~600 tokens in). Calls are
counted by the budget guard from Chapter 7 (MAX_MODEL_CALLS in .env).
"""
from aie.agent_eval import describe, pass_rate
from aie.guard import BUDGET
from aie.models import chat
from aie.ragkit import build, evaluate, load_cases
from aie.rerank import RERANK_SYSTEM, apply_order, parse_order, rerank_prompt
from aie.retrieval import hybrid_search

chunks, vec, kw = build(size=400, overlap=60)     # swap in the Bedrock embedder to be realistic
model = chat("fast")


def reranked(question: str) -> list:
    pool = hybrid_search(vec, kw, question, k=8)             # recall first: a wide net ...
    reply = model.invoke([("system", RERANK_SYSTEM), ("human", rerank_prompt(question, pool))])
    return apply_order(pool, parse_order(reply.text, len(pool)))     # ... then precision


for kind in ("words", "paraphrase"):
    cases = [c for c in load_cases() if c["kind"] == kind]
    before = evaluate(lambda q: hybrid_search(vec, kw, q, k=8), cases, 3)
    after = evaluate(reranked, cases, 3)
    print(f"{kind:<10} before recall@3={before['recall']:.2f} MRR={before['mrr']:.2f}"
          f" | after recall@3={after['recall']:.2f} MRR={after['mrr']:.2f}")
    print(f"{'':<10} found-all after: {describe(pass_rate(after['found_all']))}")
print(BUDGET.summary())
