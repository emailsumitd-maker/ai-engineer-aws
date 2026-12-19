"""Load the data pack (raw if downloaded, sample otherwise) and show what is in it."""
import json
from collections import Counter

from aie import config
from aie.data import (data_dir, dossier, load_attack, load_epss, load_kev,
                      load_sigma)

base = data_dir("auto")
import os
print("reading from:", os.path.relpath(base, config.ROOT))

kev = load_kev(base / "kev.json")
epss = load_epss(base / "epss.csv.gz")
attack = load_attack(base / "attack.json")
sigma = load_sigma(base / "sigma")

print(f"KEV entries: {len(kev)}   EPSS rows: {len(epss)}")
print(f"ATT&CK techniques: {len(attack)}   Sigma rules: {len(sigma)}")

tactics = Counter(t for a in attack for t in a["tactics"])
print("techniques per tactic:", dict(tactics))
print("Sigma rules per technique:", dict(Counter(t for r in sigma for t in r["techniques"])))

first = next(iter(kev))
d = dossier(first)
print(f"\ndossier for {first}:")
print("  in KEV:", d["in_kev"], "| ransomware use:", d["kev"]["knownRansomwareCampaignUse"])
print("  EPSS:", d["epss"])
print("  record:", json.dumps(d["record"]["cvss"]), d["record"]["cwes"], d["record"]["products"])
miss = dossier("CVE-2099-9999")
print("\nunknown CVE -> in_kev:", miss["in_kev"], "| record:", miss["record"])
