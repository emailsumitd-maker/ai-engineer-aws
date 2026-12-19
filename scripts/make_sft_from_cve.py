"""Build SFT files from REAL CVE records (the real-data path of Chapter 40).

    uv run python scripts/make_sft_from_cve.py data/raw/cve --limit 3000

Reads CVE JSON 5 files (Chapter 5 shows how to download the CVE List), keeps records that have an
English description and a CVSS vector, and labels each with attack_vector and needs_login taken
from that vector (AV and PR). The labels are somebody else's scoring, so they are noisy: use them
to teach a format and a reading habit, then judge the model on cases you labelled yourself.
Writes out/sft_real/train.jsonl and val.jsonl (9 to 1 split by id).
"""
import argparse
from pathlib import Path

from aie import config
from aie.data import load_cve_record
from aie.sftdata import from_cve_record, split_by_id, write_jsonl

ap = argparse.ArgumentParser()
ap.add_argument("folder")
ap.add_argument("--limit", type=int, default=3000)
args = ap.parse_args()

records = {}
for path in sorted(Path(args.folder).rglob("CVE-*.json")):
    rec = load_cve_record(path)
    sft = from_cve_record(rec)
    if sft and rec["id"] not in records:
        records[rec["id"]] = sft
    if len(records) >= args.limit:
        break
train_ids, val_ids = split_by_id(list(records), 0.1)
out = config.ROOT / "out" / "sft_real"
write_jsonl([records[i] for i in train_ids], out / "train.jsonl")
write_jsonl([records[i] for i in val_ids], out / "val.jsonl")
print(f"{len(records)} usable records: {len(train_ids)} train, {len(val_ids)} validation -> {out}")
