"""The same search through LangChain's vector store interface. Needs Bedrock.

Why bother: every LangChain vector store (in memory, S3 Vectors, OpenSearch, Postgres) has the
same add_documents and similarity_search calls, so you can swap the store without rewriting
the agent (Chapter 16 does exactly that).
"""
from langchain_aws import BedrockEmbeddings
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

from aie import config
from aie.corpus import load_notes

embeddings = BedrockEmbeddings(model_id=config.model_id("embed"), region_name=config.AWS_REGION)
store = InMemoryVectorStore(embeddings)

store.add_documents([
    Document(id=d["id"], page_content=d["text"], metadata=d["metadata"]) for d in load_notes()
])

for question in ("How does malware survive a restart of the computer?",
                 "Hidden commands are being sent inside lookups for website names."):
    print("\n" + question)
    for doc in store.similarity_search(question, k=3):
        print("  ", doc.id, "-", doc.metadata["title"])
