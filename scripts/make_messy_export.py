"""Write a SYNTHETIC, deliberately messy ticket export for practising the data audit.

400 rows, seeded, so it is the same every time. The problems are put in on purpose: duplicate
ids, three date formats, an almost empty column, padded values, damaged accents, e-mail
addresses and phone numbers in the text, and one fake access key (the value is the shape AWS
documents for examples, not a real key). No real person or company appears.
"""
import csv
import random
from pathlib import Path

rng = random.Random(7)
out = Path(__file__).resolve().parents[1] / "data" / "sample" / "tickets_messy.csv"
out.parent.mkdir(parents=True, exist_ok=True)
months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
texts = [
    "Scanner reports an old library on host web-{n}. Please check.",
    "Contact {name}@example.org about the VPN gateway upgrade.",
    "Call the on-call engineer on +44 20 7946 0{d:03d} before patching db-{n}.",
    "Caf\u00c3\u00a9 portal shows a login error after the update.",
    "Config pasted by mistake: key AKIAIOSFODNN7EXAMPLE was found in the ticket.",
    "Weekly report: no change.",
]
rows = []
for i in range(400):
    ticket = f"T-{1000 + i}" if rng.random() > 0.03 else f"T-{1000 + rng.randint(0, i)}"
    day, month = rng.randint(1, 28), rng.randint(1, 6)
    style = rng.choice([0, 0, 0, 1, 2])
    opened = (f"2026-{month:02d}-{day:02d}" if style == 0
              else f"{day}/{month}/2026" if style == 1 else f"{day}-{months[month - 1]}-2026")
    text = rng.choice(texts).format(n=rng.randint(1, 90), name=f"user{rng.randint(1, 50)}",
                                    d=rng.randint(0, 999))
    rows.append({"ticket_id": ticket, "opened": opened,
                 "severity": rng.choice(["High", "Medium", "Low", " High", "Medium "]),
                 "owner": rng.choice(["", "team-a", "team-b"]) if rng.random() > 0.2 else "",
                 "resolution_code": "" if rng.random() > 0.04 else "R1",
                 "text": text})
with out.open("w", newline="", encoding="utf-8") as fh:
    writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print(f"wrote {len(rows)} SYNTHETIC rows to {out.relative_to(Path.cwd()) if out.is_absolute() else out}")
