"""Check a model-written SQL query before it runs. Offline, no database needed.

The model's SQL is untrusted input, like a user's text. This checker accepts one read-only
SELECT over allowed tables and returns it with a row limit added. It is a LOCK ON THE DOOR, not
the whole security story: the real limits are the read-only role and the workgroup's scan cap
(see the chapter). Anything the checker cannot understand is refused.
"""
import re
from dataclasses import dataclass, field

BLOCKED = {"insert", "update", "delete", "drop", "create", "alter", "truncate", "merge",
           "grant", "revoke", "call", "unload", "into", "msck", "repair", "vacuum", "optimize"}
AFTER_TABLE = {"where", "group", "order", "limit", "on", "using", "join", "inner", "left",
               "right", "full", "cross", "union", "intersect", "except", "having", "offset",
               "natural", "window", "fetch"}


@dataclass
class SqlCheck:
    ok: bool
    sql: str = ""
    problems: list = field(default_factory=list)
    tables: list = field(default_factory=list)


# [snip:mask]
def mask(sql: str) -> str:
    """Replace the inside of quoted text with underscores, so words inside strings are ignored."""
    def blank(m):
        return m.group(0)[0] + "_" * (len(m.group(0)) - 2) + m.group(0)[-1]
    return re.sub(r"'(?:[^']|'')*'|\"(?:[^\"]|\"\")*\"", blank, sql)
# [/snip]


def _tables(tokens: list, ctes: set) -> list:
    """Names that follow FROM and JOIN (also comma lists), minus CTE names."""
    found, i = [], 0
    while i < len(tokens):
        if tokens[i] in ("from", "join"):
            i += 1
            while i < len(tokens):
                if tokens[i] == "(":
                    break
                name = tokens[i]
                found.append(name)
                i += 1
                if i < len(tokens) and tokens[i] == "as":
                    i += 2
                elif i < len(tokens) and re.fullmatch(r"[a-z_]\w*", tokens[i]) \
                        and tokens[i] not in AFTER_TABLE:
                    i += 1
                if i < len(tokens) and tokens[i] == ",":
                    i += 1
                    continue
                break
        else:
            i += 1
    return [t for t in found if t not in ctes]


# [snip:check]
def check_sql(sql: str, allowed_tables: set, max_rows: int = 100,
              database: str = None) -> SqlCheck:
    text = sql.strip()
    masked = mask(text).lower()
    problems = []
    if "--" in masked or "/*" in masked:
        problems.append("comments are not allowed")
    body = masked.rstrip().rstrip(";").rstrip()
    if ";" in body:
        problems.append("only one statement is allowed")
    tokens = re.findall(r"[a-z_][\w.]*|\d+|[(),*]", body)
    if not tokens or tokens[0] not in ("select", "with"):
        problems.append("only SELECT queries are allowed")
    for word in sorted(BLOCKED & set(tokens)):
        problems.append(f"the word '{word}' is not allowed")
# [/snip]
# [snip:tables]
    ctes = set(re.findall(r"(?:\bwith|,)\s*([a-z_]\w*)\s+as\s*\(", body))
    tables = _tables(tokens, ctes)
    for name in tables:
        *schema, table = name.split(".")
        if schema and schema != [database]:
            problems.append(f"schema '{'.'.join(schema)}' is not allowed")
        elif table not in allowed_tables:
            problems.append(f"table '{table}' is not allowed")
    if not tables and not problems:
        problems.append("no table found in the query")
    if problems:
        return SqlCheck(False, problems=problems, tables=tables)
    return SqlCheck(True, _limit(text.rstrip().rstrip(";").rstrip(), body, max_rows), [], tables)
# [/snip]


def _limit(sql: str, body: str, max_rows: int) -> str:
    """Add LIMIT max_rows, or lower a larger LIMIT, on the outer query."""
    m = re.search(r"\blimit\s+(\d+)\s*$", body)
    if not m:
        return f"{sql}\nLIMIT {max_rows}"
    if int(m.group(1)) <= max_rows:
        return sql
    return re.sub(r"(?i)\blimit\s+\d+\s*$", f"LIMIT {max_rows}", sql)
