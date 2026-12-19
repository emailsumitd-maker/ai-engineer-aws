"""Use an Amazon S3 Vectors index through the same search() call as the local indexes.

The conversion helpers are plain Python and tested. The S3VectorsIndex class needs
langchain-aws and AWS access.
"""
from types import SimpleNamespace


def store_key(chunk_id: str) -> str:
    """Vector keys avoid '#' so they are safe in every API and URL: SYN-001#0 -> SYN-001-0."""
    return chunk_id.replace("#", "-")


# [snip:filter]
def to_s3_filter(flt: dict):
    """Turn {'platform': 'linux'} into the {'platform': {'$eq': 'linux'}} form S3 Vectors uses.

    Only $eq is shown on the LangChain page; $in and $and follow the operator style of
    the S3 Vectors query filter (listed as unconfirmed in book/CHECKS.md).
    """
    if not flt:
        return None
    parts = []
    for key, want in flt.items():
        op = {"$in": list(want)} if isinstance(want, (list, tuple, set)) else {"$eq": want}
        parts.append({key: op})
    return parts[0] if len(parts) == 1 else {"$and": parts}
# [/snip]


def to_chunk(doc) -> SimpleNamespace:
    """Rebuild what the evaluation code needs from a LangChain Document."""
    meta = dict(doc.metadata)
    return SimpleNamespace(id=getattr(doc, "id", None) or meta.get("chunk_id", ""),
                           doc_id=meta.get("doc_id", ""), text=doc.page_content,
                           start=meta.get("start", 0), metadata=meta)


def to_documents(chunks: list) -> list:
    """Chunks -> LangChain Documents. The chunk id and offset travel in the metadata."""
    from langchain_core.documents import Document
    return [Document(id=store_key(c.id), page_content=c.text,
                     metadata={**c.metadata, "chunk_id": c.id, "start": c.start})
            for c in chunks]


class S3VectorsIndex:
    """Same .search(query, k, flt) -> [(chunk, score)] as VectorIndex, backed by S3 Vectors.

    Scores returned by the store are distances (lower is closer); we return 1 - distance for
    cosine so that 'bigger is better' holds as in the local index.
    """

    # [snip:s3index]
    def __init__(self, bucket: str, index: str, embedder, region: str = None):
        from langchain_aws.vectorstores import AmazonS3Vectors
        self.store = AmazonS3Vectors(vector_bucket_name=bucket, index_name=index,
                                     embedding=embedder, region_name=region,
                                     create_index_if_not_exist=False)

    def add(self, chunks: list) -> None:
        docs = to_documents(chunks)
        for i in range(0, len(docs), 100):            # small batches; the API accepts up to 500
            self.store.add_documents(docs[i:i + 100])

    def search(self, query: str, k: int = 5, flt: dict = None) -> list:
        kwargs = {"k": k}
        if flt:
            kwargs["filter"] = to_s3_filter(flt)
        hits = self.store.similarity_search_with_score(query, **kwargs)
        return [(to_chunk(doc), 1.0 - float(dist)) for doc, dist in hits]
    # [/snip]

    def delete_everything(self) -> None:
        """Documented behaviour: delete() with no ids removes the WHOLE index."""
        self.store.delete()
