"""Remember embeddings on disk so a text is never paid for twice. Plain Python.

The key includes the embedding model's name, because vectors from different models cannot be
compared and must never be mixed in one index.
"""
import hashlib
import json
from pathlib import Path

CHARS_PER_TOKEN = 4.7        # AWS gives about 4.7 characters per token for English (Titan docs)


def estimate_tokens(texts: list) -> int:
    """Rough token count for budgeting. Use the billing numbers for real costs."""
    return int(sum(len(t) for t in texts) / CHARS_PER_TOKEN) + 1


class CachedEmbedder:
    """Wrap any embedder (embed_documents / embed_query). Texts seen before are not re-sent."""

    def __init__(self, inner, model_name: str, path):
        self.inner, self.model_name, self.path = inner, model_name, Path(path)
        self.calls = 0           # how many texts were actually sent to the inner embedder
        self._store = (json.loads(self.path.read_text(encoding="utf-8"))
                       if self.path.exists() else {})

    def _key(self, text: str) -> str:
        return hashlib.sha256(f"{self.model_name}\n{text}".encode("utf-8")).hexdigest()

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._store), encoding="utf-8")

    # [snip:cache]
    def embed_documents(self, texts: list) -> list:
        missing = [t for t in dict.fromkeys(texts) if self._key(t) not in self._store]
        if missing:
            for text, vec in zip(missing, self.inner.embed_documents(missing)):
                self._store[self._key(text)] = list(vec)
            self.calls += len(missing)
            self._save()
        return [self._store[self._key(t)] for t in texts]
    # [/snip]

    def embed_query(self, text: str) -> list:
        key = self._key("q:" + text)
        if key not in self._store:
            self._store[key] = list(self.inner.embed_query(text))
            self.calls += 1
            self._save()
        return self._store[key]
