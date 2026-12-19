"""Write SYNTHETIC scanner-style tables for the text-to-SQL chapter (seeded; nothing is real).

    data/sample/findings.csv      one row per finding on an asset (2,000 rows)
    data/sample/kev_flags.csv     which CVE ids are on a KEV-style list (synthetic ids)
    data/sample/epss_scores.csv   a probability-style score per CVE id (synthetic)

The shapes copy what a scanner export and the public CISA KEV and FIRST EPSS files look like,
so the SQL you learn here carries over to the real files (download links: Chapter 5).
"""
import csv
import random
from datetime import date, timedelta

from aie import config

OUT = config.DATA_DIR / "sample"
OUT.mkdir(parents=True, exist_ok=True)
rng = random.Random(39)

TEAMS = ["payments", "web", "data", "platform", "mobile"]
SEVERITIES = [("critical", 0.08), ("high", 0.27), ("medium", 0.45), ("low", 0.20)]
START = date(2026, 1, 1)

cves = [f"CVE-2099-{i:04d}" for i in range(1, 121)]
kev = sorted(rng.sample(cves, 14))
epss = {c: round(min(0.99, rng.random() ** 3 + (0.5 if c in kev else 0)), 4) for c in cves}

rows = []
for n in range(1, 2001):
    sev = rng.choices([s for s, _ in SEVERITIES], [w for _, w in SEVERITIES])[0]
    cve = rng.choice(cves)
    first = START + timedelta(days=rng.randrange(0, 330))
    days_open = int(rng.expovariate(1 / {"critical": 12, "high": 25, "medium": 50, "low": 80}[sev]))
    fixed = first + timedelta(days=days_open)
    is_fixed = fixed <= date(2026, 12, 15) and rng.random() < 0.8
    rows.append({"finding_id": n, "asset": f"srv-{rng.randrange(1, 61):03d}",
                 "team": rng.choice(TEAMS), "cve_id": cve, "severity": sev,
                 "first_seen": first.isoformat(),
                 "fixed_on": fixed.isoformat() if is_fixed else "",
                 "status": "fixed" if is_fixed else "open"})

with open(OUT / "findings.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
with open(OUT / "kev_flags.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["cve_id", "date_added", "ransomware_use"])
    for c in kev:
        w.writerow([c, (START + timedelta(days=rng.randrange(0, 300))).isoformat(),
                    rng.choice(["Known", "Unknown"])])
with open(OUT / "epss_scores.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["cve_id", "epss"])
    for c in cves:
        w.writerow([c, epss[c]])
print(f"wrote {len(rows)} findings, {len(kev)} KEV ids, {len(epss)} scores to {OUT}")
