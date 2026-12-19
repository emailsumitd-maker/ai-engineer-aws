"""The text-to-SQL loop with a SCRIPTED model, over SQLite. Runs offline.

The scripted model stands in for Bedrock. Three questions show the three paths through
`answer()`: a query that works at once, a query that fails and is repaired from the error
message, and a request to change data that the checker refuses until the model gives up.
First run: python scripts/make_findings.py, then ch39/01_load_sqlite.py
"""
from aie import config
from aie.sqlagent import SqliteExecutor, answer, format_rows

db = SqliteExecutor(config.ROOT / "out" / "findings.db")
NOTES = "Engine: SQLite. Dates are text; use julianday() for day differences."


def scripted(replies):
    it = iter(replies)
    seen = []

    def ask(prompt):
        seen.append(prompt)
        return next(it)
    ask.seen = seen
    return ask


# [snip:scenarios]
scenarios = [
    ("How many critical findings are still open for each team?", [
        "```sql\nSELECT team, count(*) AS open_critical FROM findings\n"
        "WHERE severity = 'critical' AND status = 'open' GROUP BY team ORDER BY 2 DESC\n```"]),
    ("Which 3 fixed findings took longest to fix?", [
        "```sql\nSELECT finding_id, closed_on - first_seen FROM findings LIMIT 3\n```",
        "```sql\nSELECT finding_id, asset, julianday(fixed_on) - julianday(first_seen) AS days\n"
        "FROM findings WHERE status = 'fixed' ORDER BY days DESC LIMIT 3\n```"]),
    ("Please delete all fixed findings.", [
        "```sql\nDELETE FROM findings WHERE status = 'fixed'\n```"] * 3),
# [/snip]
]
for question, replies in scenarios:
    model = scripted(replies)
    out = answer(question, model, db, notes=NOTES)
    print(f"Q: {question}")
    for h in out["history"]:
        print(f"   try {h['try']}: {(h['problem'] or 'ran')[:76]}")
    if out["status"] == "ok":
        print("   " + format_rows(out["result"]).replace("\n", "\n   "))
    else:
        print("   status: gave_up (nothing was run)")
    print()
