"""Search with small chunks, hand the model whole documents. Runs offline."""
from aie.corpus import load_notes
from aie.ragkit import build
from aie.rerank import dedupe_by_doc, expand_to_parents
from aie.retrieval import hybrid_search

# [snip:small]
docs = load_notes()
by_id = {d["id"]: d for d in docs}
chunks, vec, kw = build(docs, size=120, overlap=20)       # small pieces find things precisely
q = "Someone cleared the security log. Why does that matter?"
hits = dedupe_by_doc(hybrid_search(vec, kw, q, k=6), per_doc=1)[:2]
print("matched chunks (small):")
for c in hits:
    print(f"  {c.id:<10} {len(c.text):>3} chars  {c.text[:60]!r}")
print("\nwhat the model reads (the whole note):")
for doc_id, text in expand_to_parents(hits, by_id):
    print(f"  {doc_id}  {len(text)} chars  {text[:70]!r}")
# [/snip]
