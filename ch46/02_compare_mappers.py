"""Score two mappers on the same cases, compare them, and test the checker. Runs offline.

Both mappers are rule-based STAND-INS. The numbers test the machinery; they say nothing about
a model. The 12 cases are SYNTHETIC and cover three techniques: far too few to trust a result.
"""

import json

from aie.data import data_dir, load_attack
from aie.evalstats import cases_needed, gate
from aie.mapper import (
    Catalogue,
    Mapped,
    MappingDecision,
    check_mapping,
    evaluate,
    name_mapper,
    retrieval_mapper,
)

catalogue = Catalogue(load_attack(data_dir("sample") / "attack.json"), "sample")
cases = [
    json.loads(line)
    for line in (data_dir("sample") / "mapper_cases.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]

a = evaluate("name_mapper", cases, name_mapper, catalogue)
b = evaluate("retrieval_mapper", cases, retrieval_mapper, catalogue)
for r in (a, b):
    print(
        f"{r['name']:<17} precision {r['precision']:.2f}  recall {r['recall']:.2f}  "
        f"F1 {r['f1']:.2f}  exactly right {sum(r['correct'].values())}/{r['n']}"
    )

ids = [c["id"] for c in cases]
verdict = gate([a["correct"][i] for i in ids], [b["correct"][i] for i in ids])
print(
    f"\ngate (name_mapper as baseline, retrieval_mapper as candidate): "
    f"{'PASS' if verdict['passed'] else 'FAIL'}, exact p = {verdict['p']:.3f}"
)
print("the one case retrieval_mapper gets wrong:", [i for i in ids if not b["correct"][i]])
share = 3 / len(cases)
print(
    f"to SEE a gap like 'only the candidate right in {share:.0%} of cases' reliably you need "
    f"about {cases_needed(0.0, share)} cases"
)

print("\nthe checker against three answers a careless model could give:")
report = "The actor ran an encoded PowerShell command on the file server."
bad = {
    "unknown technique": MappingDecision(
        techniques=[Mapped(technique_id="T9999", evidence="encoded PowerShell command")],
        data_source="sample",
    ),
    "invented evidence": MappingDecision(
        techniques=[
            Mapped(
                technique_id="T1059.001",
                evidence="the actor stole credentials from the domain controller",
            )
        ],
        data_source="sample",
    ),
    "duplicate technique": MappingDecision(
        techniques=[
            Mapped(technique_id="T1059.001", evidence="encoded PowerShell command"),
            Mapped(technique_id="T1059.001", evidence="encoded PowerShell command"),
        ],
        data_source="sample",
    ),
}
for label, decision in bad.items():
    print(f"  {label}: {check_mapping(decision, report, catalogue)}")
good = retrieval_mapper(report, catalogue)
print(f"  a good answer: {check_mapping(good, report, catalogue) or 'no problems'}")
