"""Estimate embedding volume BEFORE you pay for it. Runs on the sample; run it again on real data."""
from aie.chunking import chunk_document
from aie.corpus import load_attack_docs, load_notes, load_sigma_docs
from aie.embedcache import estimate_tokens

docs = load_notes() + load_attack_docs() + load_sigma_docs()
for size in (400, 1000):
    chunks = [c for d in docs for c in chunk_document(d["id"], d["text"], d["metadata"], size)]
    tokens = estimate_tokens([c.text for c in chunks])
    print(f"chunk size {size:<5} chunks={len(chunks):<5} estimated tokens={tokens:,}")
print("\nMultiply the token figure by the current Bedrock price for your embedding model")
print("(see the Bedrock pricing page). Do this BEFORE embedding a large real corpus.")
