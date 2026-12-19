"""Write 240 SYNTHETIC vulnerability descriptions with known answers, for comparing systems.

Invented CVE-2099 ids and made-up wording from templates (seeded: same file every time). Each
case has the facts a reader must find (attack vector, login needed, impact) and, in about a
third of the cases, a DISTRACTOR sentence that mentions words like 'authenticated' or 'internet'
without describing the flaw. Output: data/eval/triage_eval_240.jsonl
"""
import json
from pathlib import Path

from aie.triage_gen import make_cases

rows = make_cases(240, seed=28, first_id=2000)

out = Path(__file__).resolve().parents[1] / "data" / "eval" / "triage_eval_240.jsonl"
out.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
print(f"wrote {len(rows)} cases to {out.relative_to(out.parents[2])}")
