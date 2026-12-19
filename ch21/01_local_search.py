"""Compare keyword search and vector search on labelled questions. Runs offline.

The 'vector' here is the local trigram HashEmbedder, NOT a semantic model.
"""
from aie.agent_eval import describe, pass_rate
from aie.ragkit import build, evaluate, load_cases

chunks, vec, kw = build(size=400, overlap=60)
K = 3

# [snip:local]
for kind in ("words", "paraphrase"):
    cases = [c for c in load_cases() if c["kind"] == kind]
    print(f"--- questions that {'share words with' if kind == 'words' else 'avoid the words of'}"
          f" the answer note ({len(cases)} questions)")
    for name, index in [("keyword (BM25)", kw), ("vector (trigram)", vec)]:
        r = evaluate(lambda q: [c for c, _ in index.search(q, k=10)], cases, K)
        print(f"{name:<18} recall@{K}={r['recall']:.2f} MRR={r['mrr']:.2f} "
              f"found-all {describe(pass_rate(r['found_all']))}")
# [/snip]
