"""Search the S3 Vectors index, with and without a filter, and score it."""
import os

from langchain_aws import BedrockEmbeddings

from aie import config
from aie.agent_eval import describe, pass_rate
from aie.embedcache import CachedEmbedder
from aie.ragkit import evaluate, load_cases
from aie.vecstore import S3VectorsIndex

BUCKET, INDEX = os.environ["VECTOR_BUCKET"], os.getenv("VECTOR_INDEX", "notes-v1")
model = config.model_id("embed")
embedder = CachedEmbedder(BedrockEmbeddings(model_id=model, region_name=config.AWS_REGION),
                          model, config.OUT_DIR / "embeddings_cache.json")
index = S3VectorsIndex(BUCKET, INDEX, embedder, region=config.AWS_REGION)

# [snip:search]
q = "attackers keep access with a scheduled command"
for flt in (None, {"platform": "linux"}):
    hits = index.search(q, k=3, flt=flt)
    print(f"filter={flt}")
    for chunk, score in hits:
        print(f"   {chunk.doc_id:<8} score={score:.3f} platform={chunk.metadata['platform']}")
# [/snip]

K = 3
for kind in ("words", "paraphrase"):
    cases = [c for c in load_cases() if c["kind"] == kind]
    r = evaluate(lambda question: [c for c, _ in index.search(question, k=10)], cases, K)
    print(f"S3 Vectors, {kind:<10} recall@{K}={r['recall']:.2f} MRR={r['mrr']:.2f} "
          f"found-all {describe(pass_rate(r['found_all']))}")
