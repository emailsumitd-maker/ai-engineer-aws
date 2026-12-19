"""Keyword search (BM25) and a hashing 'embedder' for local experiments. numpy only.

BM25 ranks by shared words, weighted by how rare each word is. HashEmbedder turns text into a
fixed-length vector from its 3-letter pieces. It is NOT a semantic model: it cannot know that
'reboot' and 'restart' mean the same thing. It exists so every retrieval mechanic in this
course can run and be tested without a model. Chapter 21 swaps in Bedrock embeddings.
"""
import math
import re
import zlib
from collections import Counter

import numpy as np

WORD = re.compile(r"[a-z0-9]+")
STOP = frozenset("a an the of to in on for and or is are was were be by with as at it its this "
                 "that from do does how what which who we our us if so not no can".split())


def tokenize(text: str) -> list:
    return [w for w in WORD.findall(text.lower()) if w not in STOP]


class BM25:
    def __init__(self, texts: list, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.docs = [Counter(tokenize(t)) for t in texts]
        self.lengths = np.array([sum(d.values()) for d in self.docs], dtype=float)
        self.avg = float(self.lengths.mean()) if len(texts) else 0.0
        df = Counter(w for d in self.docs for w in d)
        n = len(texts)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

# [snip:bm25]
    def scores(self, query: str) -> np.ndarray:
        out = np.zeros(len(self.docs))
        for w in set(tokenize(query)):
            if w not in self.idf:
                continue
            for i, d in enumerate(self.docs):
                tf = d.get(w, 0)
                if tf:
                    norm = tf + self.k1 * (1 - self.b + self.b * self.lengths[i] / self.avg)
                    out[i] += self.idf[w] * tf * (self.k1 + 1) / norm
        return out
# [/snip]


class HashEmbedder:
    """Deterministic bag-of-trigrams vectors, length-normalised. Same input, same output."""

    def __init__(self, dims: int = 512):
        self.dims = dims

    def _vec(self, text: str) -> np.ndarray:
        v = np.zeros(self.dims)
        for w in tokenize(text):
            padded = f"^{w}$"
            for i in range(len(padded) - 2):
                v[zlib.crc32(padded[i:i + 3].encode()) % self.dims] += 1.0
        n = np.linalg.norm(v)
        return v / n if n else v

    def embed_documents(self, texts: list) -> list:
        return [self._vec(t).tolist() for t in texts]

    def embed_query(self, text: str) -> list:
        return self._vec(text).tolist()
