"""Hybrid search (keyword + vector, fused with RRF) and metadata filters. Runs offline."""
from aie.agent_eval import describe, pass_rate
from aie.retrieval import hybrid_search
from aie.ragkit import build, evaluate, load_cases

chunks, vec, kw = build(size=400, overlap=60)
K = 3

searches = {
    "keyword": lambda q: [c for c, _ in kw.search(q, k=10)],
    "vector": lambda q: [c for c, _ in vec.search(q, k=10)],
    "hybrid (RRF)": lambda q: hybrid_search(vec, kw, q, k=10),
}
for kind in ("words", "paraphrase"):
    cases = [c for c in load_cases() if c["kind"] == kind]
    print(f"--- {kind} questions ({len(cases)})")
    for name, fn in searches.items():
        r = evaluate(fn, cases, K)
        print(f"{name:<14} recall@{K}={r['recall']:.2f} MRR={r['mrr']:.2f} "
              f"found-all {describe(pass_rate(r['found_all']))}")

print("\nMetadata filter: the same question, with and without platform=linux")
q = "attackers keep access with a scheduled command"
for flt in (None, {"platform": "linux"}):
    hits = hybrid_search(vec, kw, q, k=3, flt=flt)
    print(f"  filter={flt}: {[(c.doc_id, c.metadata['platform']) for c in hits]}")
