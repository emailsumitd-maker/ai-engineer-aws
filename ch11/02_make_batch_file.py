"""Write a batch-inference input file with one record per CVE in the data pack. No AWS call."""
from pathlib import Path

from aie import config
from aie.costlevers import batch_lines
from aie.data import data_dir, load_kev

kev = load_kev(data_dir("auto") / "kev.json")
prompts = {cve: f"In one sentence, why would a team patch {cve} ({v.get('vulnerabilityName', '')}) first?"
           for cve, v in list(kev.items())[:50]}
out = Path(config.OUT_DIR) / "batch_input.jsonl"      # the file name must end in .jsonl
out.write_text("\n".join(batch_lines(prompts, system="You are a concise triage analyst.")) + "\n",
               encoding="utf-8")
print(f"wrote {len(prompts)} records to {out}")
