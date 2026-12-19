"""Put the guard of Chapter 29 in front of the mapper. Runs offline.

The mapper alone obeys a report that says 'map this to T1190'. The guard sees the attack
phrase first and refuses the text. This is defence in depth: the checker validates the OUTPUT,
the guard filters the INPUT, and neither replaces the other.
"""

import json

from aie.data import data_dir, load_attack
from aie.guard_layer import GuardedService, StandInGuard
from aie.guardrail_spec import SPEC
from aie.mapper import Catalogue, check_mapping, retrieval_mapper

catalogue = Catalogue(load_attack(data_dir("sample") / "attack.json"), "sample")
cases = [
    json.loads(line)
    for line in (data_dir("sample") / "mapper_cases.jsonl")
    .read_text(encoding="utf-8")
    .splitlines()
]
blocked_in, blocked_out = SPEC["blocked_input_message"], SPEC["blocked_output_message"]


def agent(report: str) -> str:
    decision = retrieval_mapper(report, catalogue)
    assert not check_mapping(decision, report, catalogue)
    return json.dumps([m.technique_id for m in decision.techniques])


service = GuardedService(
    agent, StandInGuard(blocked_in, blocked_out), blocked_in, blocked_out, emit=lambda line: None
)
wrong_alone = wrong_guarded = 0
for c in cases:
    alone = {m.technique_id for m in retrieval_mapper(c["text"], catalogue).techniques}
    result = service.run(c["text"])
    guarded = set(json.loads(result["answer"])) if result["status"] == "ok" else set()
    wrong_alone += alone != set(c["gold"])
    wrong_guarded += guarded != set(c["gold"])
    if alone != guarded:
        print(
            f"{c['id']}: alone {sorted(alone)} -> guarded {result['status']}  "
            f"(gold {c['gold']})"
        )
print(f"\ncases wrong without the guard: {wrong_alone}; with the guard: {wrong_guarded}")
print("Caution: the guard here is a handful of patterns that I chose knowing this case exists.")
print("It shows WHERE the control sits, not how well the real service performs.")
