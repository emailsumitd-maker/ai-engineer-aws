"""Run one checked query on the real Athena workgroup and print what it scanned.

Needs the stack of this chapter and the three CSV files uploaded (see the Provision steps).
    uv run python ch39/05_athena_live.py "SELECT team, count(*) FROM findings GROUP BY team"
Cost: one query; Athena bills at least the 10 MB minimum (about $0.00005 at $5 per TB).
"""
import sys

import boto3

from aie import config
from aie.sqlagent import TABLES, AthenaExecutor, ExecutionError, format_rows
from aie.sqlguard import check_sql

DEFAULT = "SELECT severity, count(*) FROM findings GROUP BY severity"
sql = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
verdict = check_sql(sql, set(TABLES), max_rows=100, database="aie")
if not verdict.ok:
    sys.exit("refused before sending: " + "; ".join(verdict.problems))

athena = boto3.client("athena", region_name=config.AWS_REGION)
executor = AthenaExecutor(athena, "aie-text-to-sql", "aie")
print("sending:\n" + verdict.sql + "\n")
try:
    result = executor.run(verdict.sql)
except ExecutionError as exc:
    sys.exit(f"Athena says: {exc}")
print(format_rows(result))
print(f"\nbytes scanned: {result.scanned_bytes:,}")
