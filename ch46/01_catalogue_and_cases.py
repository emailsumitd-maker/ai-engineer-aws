"""Look at what the mapper works with. Runs offline on SYNTHETIC data.

    uv run python scripts/make_mapper_sample.py      (once)
    uv run python ch46/01_catalogue_and_cases.py
With the real ATT&CK file downloaded (Chapter 3), the catalogue has hundreds of techniques.
"""

import json

from aie.data import data_dir, load_attack
from aie.mapper import Catalogue

base = data_dir("auto")
catalogue = Catalogue(load_attack(base / "attack.json"), base.name)
print(f"catalogue: {len(catalogue.items)} techniques from {base.name!r} data")
for t in catalogue.items[:5]:
    print(f"  {t['id']:<10} {t['name']}  {t['tactics']}")

path = data_dir("sample") / "mapper_cases.jsonl"
cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
print(f"\n{len(cases)} cases in {path.name}; first five:")
for c in cases[:5]:
    print(f"  {c['id']}  gold={c['gold']}  {c['text'][:60]}")
print(
    f"\ncases with no right answer (must map to nothing): "
    f"{sum(not c['gold'] for c in cases)} of {len(cases)}"
)

query = "The intruder ran an encoded PowerShell script"
print(f"\nkeyword search for: {query!r}")
for score, t in catalogue.top(query, k=3):
    print(f"  {score:5.2f}  {t['id']:<10} {t['name']}")
