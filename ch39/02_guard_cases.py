"""What does the SQL checker accept and refuse? Runs offline: no database, no model."""
from aie.sqlguard import check_sql

ALLOWED = {"findings", "kev_flags", "epss_scores"}
CASES = [
    ("a normal question",
     "SELECT team, count(*) AS open_critical FROM findings "
     "WHERE severity = 'critical' AND status = 'open' GROUP BY team"),
    ("a join with an alias and a CTE",
     "WITH k AS (SELECT cve_id FROM kev_flags) "
     "SELECT f.asset FROM findings f JOIN k ON f.cve_id = k.cve_id"),
    ("limit too large", "SELECT asset FROM findings LIMIT 1000000"),
    ("two statements", "SELECT 1 FROM findings; DROP TABLE findings"),
    ("a write", "DELETE FROM findings WHERE status = 'fixed'"),
    ("a table that is not allowed", "SELECT * FROM information_schema.tables"),
    ("a comma join to a secret table", "SELECT asset FROM findings, secrets"),
    ("a word inside a string is fine", "SELECT asset FROM findings WHERE team = 'drop zone'"),
    ("hidden by a comment", "SELECT asset FROM findings -- ; DROP TABLE findings"),
    ("export to S3", "UNLOAD (SELECT * FROM findings) TO 's3://x/y'"),
]
for label, sql in CASES:
    r = check_sql(sql, ALLOWED, max_rows=100, database="aie")
    print(f"{label}")
    if r.ok:
        last = r.sql.splitlines()[-1]
        print(f"    ACCEPT  tables={r.tables}  ends with: {last[-40:]!r}")
    else:
        print(f"    REFUSE  {'; '.join(r.problems)}")
