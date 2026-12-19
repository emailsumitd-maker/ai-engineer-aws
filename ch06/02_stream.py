"""Stream a reply and show when the first piece arrives."""
import time

from aie import llm
from aie.guard import BUDGET

start = time.perf_counter()
first = None
pieces = []
# [snip:stream]
for piece in llm.stream(
    [llm.user("Explain what a CVSS score is, in about 80 words.")],
    system="You are a concise security analyst.",
    max_tokens=300,
):
    if first is None:
        first = time.perf_counter() - start
    pieces.append(piece)
    print(piece, end="", flush=True)
# [/snip]

total = time.perf_counter() - start
print(f"\n\nfirst piece after {first:.2f}s, whole answer after {total:.2f}s")
print(BUDGET.summary())
