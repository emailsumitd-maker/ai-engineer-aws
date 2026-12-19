"""A tiny byte-pair encoder: why tokens are not words."""
from collections import Counter

CORPUS = [
    "remote code execution lets an attacker run code remotely",
    "the attacker used remote code execution against the server",
    "CVE-2021-44228 allows remote code execution in Apache Log4j",
    "CVE-2021-44228 is listed in the CISA KEV catalogue",
    "the attacker executed code on the server",
]


def to_words(lines):
    counts = Counter(w for line in lines for w in line.split())
    return {" ".join(w) + " _": n for w, n in counts.items()}  # '_' marks the word end


def pair_counts(words):
    counts = Counter()
    for word, n in words.items():
        sym = word.split()
        for a, b in zip(sym, sym[1:]):
            counts[(a, b)] += n
    return counts


def merge_pair(words, pair):
    a, b = pair
    out = {}
    for word, n in words.items():
        sym, new, i = word.split(), [], 0
        while i < len(sym):
            if i < len(sym) - 1 and sym[i] == a and sym[i + 1] == b:
                new.append(a + b)
                i += 2
            else:
                new.append(sym[i])
                i += 1
        out[" ".join(new)] = n
    return out


# [snip:bpe]
def train(lines, merges):
    words, learned = to_words(lines), []
    for _ in range(merges):
        counts = pair_counts(words)
        if not counts:
            break
        best = max(counts, key=counts.get)
        learned.append(best)
        words = merge_pair(words, best)
    return learned
# [/snip]


def encode(word, learned):
    sym = list(word) + ["_"]
    for a, b in learned:
        i = 0
        while i < len(sym) - 1:
            if sym[i] == a and sym[i + 1] == b:
                sym[i:i + 2] = [a + b]
            else:
                i += 1
    return sym


merges = train(CORPUS, 60)
print("first merges:", [a + b for a, b in merges[:8]])
for w in ["execution", "attacker", "Log4j", "CVE-2021-44228", "9f86d081884c7d65"]:
    toks = encode(w, merges)
    print(f"{w:<18} {len(w):>2} chars -> {len(toks):>2} tokens  {toks}")
