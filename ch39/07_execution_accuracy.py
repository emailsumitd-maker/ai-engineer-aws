"""Score text-to-SQL by RESULTS, not by wording. Runs offline over SQLite.

Two different queries can both be right, so comparing the SQL text is a poor test. Instead run the
reference query and the model's query and compare what comes back. The 'model' replies below are
fixed examples (a good one, a differently written good one, and four kinds of wrong).
"""
from aie import config
from aie.sqlagent import SqliteExecutor
from aie.sqlguard import check_sql

db = SqliteExecutor(config.ROOT / "out" / "findings.db")

CASES = [
    ("open critical per team",
     "SELECT team, count(*) FROM findings WHERE severity='critical' AND status='open' GROUP BY team",
     "SELECT team, COUNT(finding_id) AS n FROM findings "
     "WHERE status = 'open' AND severity = 'critical' GROUP BY 1"),
    ("how many CVEs are on the KEV list",
     "SELECT count(*) FROM kev_flags",
     "SELECT count(DISTINCT cve_id) FROM kev_flags"),
    ("findings per severity",
     "SELECT severity, count(*) FROM findings GROUP BY severity",
     "SELECT severity, count(*) FROM findings WHERE status = 'open' GROUP BY severity"),
    ("open findings whose CVE is on KEV",
     "SELECT count(*) FROM findings f JOIN kev_flags k ON f.cve_id = k.cve_id WHERE f.status='open'",
     "SELECT count(*) FROM findings WHERE status = 'open'"),
    ("top 3 CVEs by EPSS",
     "SELECT cve_id FROM epss_scores ORDER BY epss DESC LIMIT 3",
     "SELECT cve_id FROM epss_scores ORDER BY epss LIMIT 3"),
    ("teams with any open finding",
     "SELECT DISTINCT team FROM findings WHERE status='open'",
     "SELECT team FROM findings WHERE statuss = 'open'"),
]


# [snip:compare]
def run(sql):
    verdict = check_sql(sql, {"findings", "kev_flags", "epss_scores"})
    return db.run(verdict.sql).rows if verdict.ok else None


def same_result(reference_sql, model_sql):
    try:
        got = run(model_sql)
    except Exception as exc:                 # a query that fails is a wrong answer, not a crash
        return False, f"error: {exc}"
    want = run(reference_sql)
    return sorted(map(repr, got)) == sorted(map(repr, want)), ""
# [/snip]


right = 0
for label, reference, model_sql in CASES:
    ok, why = same_result(reference, model_sql)
    right += ok
    print(f"{'RIGHT' if ok else 'WRONG':<6}{label:<38}{why}")
print(f"\nexecution accuracy: {right}/{len(CASES)}")
