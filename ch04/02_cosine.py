"""Cosine similarity on word-count vectors: the idea, and why learned embeddings exist."""
import numpy as np

DOCS = {
    "rce-long": "an attacker can run arbitrary code on the server remotely",
    "rce-short": "RCE in the web server",
    "privesc": "a local user can gain administrator rights on the host",
    "phish": "a fake email tricks staff into entering their password",
}


def vectors(docs):
    vocab = sorted({w.lower() for d in docs.values() for w in d.split()})
    mat = np.zeros((len(docs), len(vocab)))
    for i, d in enumerate(docs.values()):
        for w in d.split():
            mat[i, vocab.index(w.lower())] += 1
    return mat


# [snip:cosine]
def cosine(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))
# [/snip]


names = list(DOCS)
v = vectors(DOCS)
print("similarity of word-count vectors (1.0 = identical direction)")
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        print(f"  {names[i]:<10} vs {names[j]:<10} {cosine(v[i], v[j]):.2f}")
