"""Why a sub-agent saves tokens: the same research, read inline or through a sub-agent."""
from aie.contextbudget import delegated_cost, inline_cost

steps, doc_tokens = 12, 3000
print(f"main agent makes {steps} model calls; every document is {doc_tokens:,} tokens\n")
print(f"{'documents':>9} {'inline':>10} {'sub-agent total':>16} {'of which main':>14} {'saving':>8}")
for docs in (2, 5, 8):
    inline = inline_cost(steps, docs, doc_tokens)
    d = delegated_cost(steps, docs, doc_tokens)
    print(f"{docs:>9} {inline:>10,} {d['total']:>16,} {d['main']:>14,} {1 - d['total'] / inline:>8.0%}")
