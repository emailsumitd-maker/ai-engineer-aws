"""A store that searches by meaning, using your Bedrock embedding model."""
from langchain_aws import BedrockEmbeddings
from langgraph.store.base import IndexConfig
from langgraph.store.memory import InMemoryStore

from aie import config

embeddings = BedrockEmbeddings(model_id=config.model_id("embed"), region_name=config.AWS_REGION)
dims = len(embeddings.embed_query("probe"))            # learn the vector size from the model
store = InMemoryStore(index=IndexConfig(embed=embeddings, dims=dims, fields=["text"]))

ns = ("alice", "notes")
store.put(ns, "n1", {"text": "Our patch window is Tuesday nights."})
store.put(ns, "n2", {"text": "Finance wants a weekly summary on Fridays."})
store.put(ns, "n3", {"text": "Use plain language, no acronyms in reports."})

for hit in store.search(ns, query="when can we deploy updates?", limit=2):
    print(f"{hit.score:.2f}  {hit.value['text']}")
