"""Embed the notes with a Bedrock embedding model and compare it with local search.

: needs AWS access to the embedding model named in MODEL_EMBED.
Cost: the sample is about a thousand tokens, a tiny fraction of a cent. Results are cached.
"""
from langchain_aws import BedrockEmbeddings

from aie import config
from aie.agent_eval import describe, pass_rate
from aie.embedcache import CachedEmbedder, estimate_tokens
from aie.corpus import load_notes
from aie.ragkit import build, evaluate, load_cases

# [snip:bedrock]
model = config.model_id("embed")          # e.g. amazon.titan-embed-text-v2:0 (pick_models.py)
inner = BedrockEmbeddings(model_id=model, region_name=config.AWS_REGION)
embedder = CachedEmbedder(inner, model, config.OUT_DIR / "embeddings_cache.json")

docs = load_notes()
print("estimated tokens to embed:", estimate_tokens([d["text"] for d in docs]))
chunks, vec, kw = build(docs, size=400, overlap=60, embedder=embedder)
print(f"embedded {len(chunks)} chunks; texts actually sent to Bedrock: {embedder.calls}")
# [/snip]

K = 3
for kind in ("words", "paraphrase"):
    cases = [c for c in load_cases() if c["kind"] == kind]
    r = evaluate(lambda q: [c for c, _ in vec.search(q, k=10)], cases, K)
    print(f"Bedrock vectors, {kind:<10} recall@{K}={r['recall']:.2f} MRR={r['mrr']:.2f} "
          f"found-all {describe(pass_rate(r['found_all']))}")
    for question, got in r["missed"]:
        print(f"   MISSED: {question[:60]!r} -> {got}")
