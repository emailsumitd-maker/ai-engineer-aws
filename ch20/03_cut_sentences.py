"""How many sentences survive chunking whole? Offline, on the 20 synthetic notes."""
from aie.chunking import sentences_kept_whole
from aie.corpus import load_notes

texts = [n["text"] for n in load_notes()]
lengths = sorted(len(s.strip()) for t in texts for s in t.replace("\n", " ").split(". ") if s.strip())
print(f"sentence length: median {lengths[len(lengths) // 2]}, longest {lengths[-1]} characters\n")
print(f"{'size':>5} {'overlap':>8} {'sentences':>10} {'kept whole':>11} {'share':>7}")
for size, overlap in [(90, 0), (90, 15), (90, 40), (160, 0), (160, 30), (400, 0), (400, 60)]:
    r = sentences_kept_whole(texts, size, overlap)
    print(f"{size:>5} {overlap:>8} {r['sentences']:>10} {r['whole']:>11} {r['share']:>7.1%}")
