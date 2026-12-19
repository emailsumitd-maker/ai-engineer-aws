"""Embed the notes and load them into an S3 Vectors index. Needs AWS.

Run only after you created the bucket and index (Section 3.1 of the chapter).
"""
import os

from langchain_aws import BedrockEmbeddings

from aie import config
from aie.chunking import chunk_document
from aie.corpus import load_notes
from aie.embedcache import CachedEmbedder
from aie.vecstore import S3VectorsIndex

BUCKET = os.environ["VECTOR_BUCKET"]          # set in .env: VECTOR_BUCKET=aie-vectors-yourname
INDEX = os.getenv("VECTOR_INDEX", "notes-v1")

model = config.model_id("embed")
embedder = CachedEmbedder(BedrockEmbeddings(model_id=model, region_name=config.AWS_REGION),
                          model, config.OUT_DIR / "embeddings_cache.json")
index = S3VectorsIndex(BUCKET, INDEX, embedder, region=config.AWS_REGION)

# [snip:load]
chunks = [c for d in load_notes()
          for c in chunk_document(d["id"], d["text"], d["metadata"], 400, 60)]
index.add(chunks)
print(f"loaded {len(chunks)} chunks into {BUCKET}/{INDEX} using {model}")
# [/snip]
