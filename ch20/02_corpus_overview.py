"""Load every document source in the data pack as retrieval documents. Runs on the sample."""
from aie.chunking import chunk_document, stats
from aie.corpus import load_attack_docs, load_notes, load_sigma_docs

# [snip:overview]
sources = {"course notes": load_notes(), "ATT&CK": load_attack_docs(),
           "Sigma": load_sigma_docs()}
for name, docs in sources.items():
    chunks = [c for d in docs for c in chunk_document(d["id"], d["text"], d["metadata"])]
    print(f"{name:<13} documents={len(docs):<4} {stats(chunks)}")
example = sources["ATT&CK"][0]
print("\nOne ATT&CK document, as the index will see it:")
print(" id      :", example["id"])
print(" metadata:", example["metadata"])
print(" text    :", example["text"][:90], "...")
# [/snip]
