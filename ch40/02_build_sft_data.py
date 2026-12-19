"""Build the training and validation files for fine-tuning. Runs offline.

Training cases come from the template generator with a NEW seed; the 240 evaluation cases of
Chapter 36 are never used for training. Writes out/sft/train.jsonl and out/sft/val.jsonl in the
`messages` format that SageMaker AI documents, then checks them.
"""
from aie import config
from aie.evalfiles import load_eval_cases
from aie.sftdata import (check_record, overlap_report, split_by_id, to_record, training_tokens,
                         write_jsonl)
from aie.triage_gen import make_cases

OUT = config.ROOT / "out" / "sft"
cases = make_cases(600, seed=40, first_id=5000)
by_id = {c["id"]: c for c in cases}
train_ids, val_ids = split_by_id(list(by_id), val_ratio=0.1)


def record(c):
    return to_record(c["text"], c["attack_vector"], c["needs_login"], c["impact"])


eval_texts = [c["text"] for c in load_eval_cases()]
# [snip:leak]
seen = set(eval_texts)
leaked = [i for i in train_ids + val_ids if by_id[i]["text"] in seen]
print(f"cases identical to an evaluation case: {len(leaked)} (removed)")
train_ids = [i for i in train_ids if i not in leaked]
val_ids = [i for i in val_ids if i not in leaked]
# [/snip]
train = [record(by_id[i]) for i in train_ids]
val = [record(by_id[i]) for i in val_ids]
write_jsonl(train, OUT / "train.jsonl")
write_jsonl(val, OUT / "val.jsonl")
print(f"train {len(train)} records, validation {len(val)} records "
      f"-> {OUT.relative_to(config.ROOT)}")

problems = [p for r in train + val for p in check_record(r)]
print(f"format problems found: {len(problems)}")
print("one training record:")
for m in train[0]["messages"]:
    print(f"  {m['role']:<10} {m['content'][:78]}")

train_texts = [r["messages"][1]["content"] for r in train]
exact = len(set(train_texts) & set(eval_texts))
near = overlap_report(train_texts, eval_texts)
print(f"\nidentical texts left in common with the 240 evaluation cases: {exact}")
print(f"evaluation texts with a near copy in training: "
      f"{near['with_near_copy']} of {near['test']} ({near['share']:.0%})")
print("These cases come from templates, so near copies are expected: this data teaches")
print("the format, not how real descriptions vary.")

for epochs in (1, 3):
    print(f"training tokens at {epochs} epoch(s): about {training_tokens(train, epochs):,}")
