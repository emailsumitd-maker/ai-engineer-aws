"""Load the three synthetic tables into SQLite and show the schema text the model will see.
Runs offline. First run: python scripts/make_findings.py
"""
import textwrap

from aie import config
from aie.sqlagent import SqliteExecutor, schema_text

db = SqliteExecutor(config.ROOT / "out" / "findings.db")
for table, file in [("findings", "findings.csv"), ("kev_flags", "kev_flags.csv"),
                    ("epss_scores", "epss_scores.csv")]:
    n = db.load_csv(table, config.DATA_DIR / "sample" / file)
    print(f"{table:<12} {n:>5} rows")

print("\nWhat the model is told about the tables:\n")
for line in schema_text().splitlines():
    print(textwrap.fill(line, 92, subsequent_indent="    "))

result = db.run("SELECT severity, count(*) FROM findings GROUP BY severity ORDER BY 2 DESC")
print("\nA first query, written by hand:")
for row in result.rows:
    print(" ", row)
