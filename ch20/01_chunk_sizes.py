"""Chunk the same notes at three sizes and see what changes. Runs offline."""
from aie.chunking import stats
from aie.ragkit import build

# [snip:sizes]
for size, overlap in [(90, 15), (160, 30), (400, 60)]:
    chunks, _, _ = build(size=size, overlap=overlap)
    print(f"size={size:<5} overlap={overlap:<4}", stats(chunks))
# [/snip]

chunks, _, _ = build(size=160, overlap=30)
print("\nHow one note looks when cut small (size=160):")
for c in [c for c in chunks if c.doc_id == "SYN-009"]:
    print(f"  {c.id} start={c.start:<4} {c.text!r}")
