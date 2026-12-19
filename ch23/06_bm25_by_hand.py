"""BM25 on three tiny documents, term by term, checked against the library. Offline."""
import math

from aie.lexical import BM25, tokenize

docs = ["clear the event logs to hide activity",
        "forward event logs to a central store",
        "a scheduled task gives persistence after a reboot"]
query = "clear logs"
bm = BM25(docs)
print("documents after tokenising:")
for i, d in enumerate(docs):
    print(f"  D{i + 1} ({int(bm.lengths[i])} words): {' '.join(tokenize(d))}")
print(f"average length {bm.avg:.2f} words; k1={bm.k1}, b={bm.b}\n")

n = len(docs)
total = [0.0] * n
for w in tokenize(query):
    df = sum(1 for d in bm.docs if w in d)
    idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
    print(f"term '{w}': appears in {df} of {n} documents, idf = {idf:.3f}")
    for i, d in enumerate(bm.docs):
        tf = d.get(w, 0)
        if not tf:
            continue
        norm = tf + bm.k1 * (1 - bm.b + bm.b * bm.lengths[i] / bm.avg)
        part = idf * tf * (bm.k1 + 1) / norm
        total[i] += part
        print(f"   D{i + 1}: tf={tf}, length factor {bm.lengths[i] / bm.avg:.2f} -> {part:.3f}")
print("\nsum by hand :", [round(float(t), 3) for t in total])
print("library     :", [round(float(x), 3) for x in bm.scores(query)])
