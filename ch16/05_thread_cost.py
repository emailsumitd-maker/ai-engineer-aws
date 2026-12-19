"""What a long thread costs, turn by turn, with and without trimming. Offline arithmetic.

Each turn: a 40-token question, then the agent calls one tool (300-token result) and writes a
120-token answer. We count the tokens SENT to the model at each turn (the whole history).
"""
from types import SimpleNamespace

from aie.lc_memory import trim_by_turns

def turn():
    return [SimpleNamespace(type="human", tokens=40), SimpleNamespace(type="tool", tokens=300),
            SimpleNamespace(type="ai", tokens=120)]


def sent(history):
    return sum(m.tokens for m in history)


history, full, trimmed = [], 0, 0
print(f"{'turn':>4} {'full thread':>12} {'keep 3 turns':>13}")
for n in range(1, 21):
    history += turn()
    a, b = sent(history), sent(trim_by_turns(history, keep_turns=3))
    full, trimmed = full + a, trimmed + b
    if n in (1, 3, 5, 10, 15, 20):
        print(f"{n:>4} {a:>12,} {b:>13,}")
print(f"\ntokens sent over 20 turns: full thread {full:,}, keep 3 turns {trimmed:,} "
      f"({trimmed / full:.0%} of the full cost)")
