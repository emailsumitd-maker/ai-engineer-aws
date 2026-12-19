"""Split documents into overlapping chunks that remember where they came from.

Plain Python. No model, no network. The rule: prefer to cut at a paragraph break, then at a
sentence end, then at a space, and only as a last resort in the middle of a word.
"""
from dataclasses import dataclass, field

SEPARATORS = ("\n\n", "\n", ". ", " ")


@dataclass
class Chunk:
    id: str                 # "<doc id>#<n>"
    doc_id: str
    text: str
    start: int              # character offset of the chunk inside the document text
    metadata: dict = field(default_factory=dict)


# [snip:cut]
def _cut(text: str, start: int, size: int) -> int:
    """Pick the end of the chunk that begins at `start`, at most `size` characters long."""
    end = min(start + size, len(text))
    if end == len(text):
        return end
    window = text[start:end]
    for sep in SEPARATORS:
        pos = window.rfind(sep)
        if pos > size * 0.4:          # do not cut so early that the chunk is tiny
            return start + pos + len(sep)
    return end
# [/snip]


# [snip:split]
def split_text(text: str, size: int = 500, overlap: int = 80) -> list:
    """Return (start, piece) pairs. Overlap repeats the end of one chunk at the next start."""
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("need size > 0 and 0 <= overlap < size")
    pieces, start = [], 0
    while start < len(text):
        end = _cut(text, start, size)
        piece = text[start:end]
        if piece.strip():
            pieces.append((start, piece.strip()))
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)   # always move forward
    return pieces
# [/snip]


# [snip:chunkdoc]
def chunk_document(doc_id: str, text: str, metadata: dict = None,
                   size: int = 500, overlap: int = 80) -> list:
    """Chunk one document. Every chunk carries the document's metadata and its own offset."""
    meta = dict(metadata or {})
    return [Chunk(f"{doc_id}#{n}", doc_id, piece, start, {**meta, "doc_id": doc_id})
            for n, (start, piece) in enumerate(split_text(text, size, overlap))]
# [/snip]


def stats(chunks: list) -> dict:
    sizes = sorted(len(c.text) for c in chunks)
    if not sizes:
        return {"chunks": 0}
    return {"chunks": len(sizes), "min": sizes[0], "median": sizes[len(sizes) // 2],
            "max": sizes[-1], "mean": round(sum(sizes) / len(sizes), 1)}


# [snip:whole]
def sentences_kept_whole(texts: list, size: int, overlap: int) -> dict:
    """Share of sentences that lie wholly inside one chunk (a cut sentence is a lost fact)."""
    total = whole = 0
    for text in texts:
        pieces = [piece for _, piece in split_text(text, size, overlap)]
        for sentence in [s.strip() for s in text.replace("\n", " ").split(". ") if s.strip()]:
            total += 1
            probe = sentence.rstrip(".")
            flat = [" ".join(p.split()) for p in pieces]
            whole += any(probe in p for p in flat)
    share = round(whole / total, 3) if total else 0.0
    return {"sentences": total, "whole": whole, "share": share}
# [/snip]
