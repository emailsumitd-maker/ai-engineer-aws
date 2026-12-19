"""Precision and recall, case by case, for the two stand-in mappers. Runs offline.

Every number in the summary of 02_compare_mappers.py is a count of three things per case:
true positives (right ids returned), false positives (wrong ids returned) and false negatives
(right ids missed). Here you can see each count and add them up by hand.
"""
import json

from aie.data import data_dir, load_attack
from aie.mapper import Catalogue, name_mapper, retrieval_mapper, score_ids

catalogue = Catalogue(load_attack(data_dir("sample") / "attack.json"), "sample")
cases = [json.loads(line) for line in (data_dir("sample") / "mapper_cases.jsonl")
         .read_text(encoding="utf-8").splitlines()]

for name, mapper in (("name_mapper", name_mapper), ("retrieval_mapper", retrieval_mapper)):
    print(f"\n{name}")
    print(f"  {'case':<8}{'gold':<22}{'returned':<22}{'tp':>3}{'fp':>3}{'fn':>3}")
    totals = [0, 0, 0]
    for c in cases:
        got = {m.technique_id for m in mapper(c["text"], catalogue).techniques}
        s = score_ids(got, set(c["gold"]))
        totals = [totals[0] + s["tp"], totals[1] + s["fp"], totals[2] + s["fn"]]
        print(f"  {c['id']:<8}{','.join(c['gold']) or '-':<22}{','.join(sorted(got)) or '-':<22}"
              f"{s['tp']:>3}{s['fp']:>3}{s['fn']:>3}")
    tp, fp, fn = totals
    print(f"  totals: tp={tp} fp={fp} fn={fn}")
    print(f"  precision = tp / (tp + fp) = {tp}/{tp + fp} = {tp / (tp + fp):.2f}")
    print(f"  recall    = tp / (tp + fn) = {tp}/{tp + fn} = {tp / (tp + fn):.2f}")
