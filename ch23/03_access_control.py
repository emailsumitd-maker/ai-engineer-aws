"""The same question asked by three roles. Code builds the filter from the role. Runs offline."""
from aie.access import access_filter, assert_no_leak
from aie.ragkit import build
from aie.retrieval import hybrid_search

_, vec, kw = build()
question = "tools that read process memory to collect passwords and hashes"
for role in ("guest", "analyst", "lead"):
    hits = hybrid_search(vec, kw, question, k=3, flt=access_filter(role))
    assert_no_leak(hits, role)                # raises if anything above the role slipped in
    shown = [(c.doc_id, c.metadata["classification"]) for c in hits]
    print(f"{role:<8} sees {shown}")
