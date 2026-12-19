"""The same 87.5% pass rate, with different amounts of evidence behind it."""
from aie.agent_eval import describe, pass_rate

for passes, n in [(7, 8), (35, 40), (70, 80), (700, 800)]:
    print(describe(pass_rate([True] * passes + [False] * (n - passes))))
