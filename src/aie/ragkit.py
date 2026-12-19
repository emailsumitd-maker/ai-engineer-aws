"""Glue for the RAG chapters: build indexes from the notes and score a search function."""
import yaml

from . import config
from .chunking import chunk_document
from .corpus import load_notes
from .lexical import HashEmbedder
from .retrieval import KeywordIndex, VectorIndex, doc_ids, recall_at_k, reciprocal_rank


def build(docs: list = None, size: int = 400, overlap: int = 60, embedder=None):
    """Chunk the documents and build both indexes: (chunks, vector index, keyword index)."""
    docs = docs if docs is not None else load_notes()
    chunks = [c for d in docs
              for c in chunk_document(d["id"], d["text"], d["metadata"], size, overlap)]
    vec = VectorIndex(embedder or HashEmbedder())
    vec.add(chunks)
    return chunks, vec, KeywordIndex(chunks)


def load_cases(path=None) -> list:
    path = path or config.DATA_DIR / "eval" / "retrieval_cases.yaml"
    return yaml.safe_load(open(path, encoding="utf-8"))


def evaluate(search, cases: list, k: int = 3) -> dict:
    """search(question) -> list of chunks, best first. Returns means and the missed questions."""
    recalls, rranks, missed = [], [], []
    for case in cases:
        got = doc_ids(search(case["question"]))
        r = recall_at_k(got, case["relevant"], k)
        recalls.append(r)
        rranks.append(reciprocal_rank(got, case["relevant"]))
        if r < 1.0:
            missed.append((case["question"], got[:k]))
    n = len(cases)
    return {"n": n, "recall": sum(recalls) / n, "mrr": sum(rranks) / n, "missed": missed,
            "found_all": [r == 1.0 for r in recalls]}
