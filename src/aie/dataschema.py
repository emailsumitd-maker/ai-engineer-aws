"""Check a downloaded data file before loading it, and say what is wrong in plain words."""
import csv
import gzip
import json
from pathlib import Path


# [snip:kev]
def check_kev(path) -> list:
    """Problems with a KEV JSON file (an empty list means it looks right)."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        return [f"cannot read as JSON: {err}"]
    items = data.get("vulnerabilities") if isinstance(data, dict) else None
    if not isinstance(items, list) or not items:
        return ["no 'vulnerabilities' list: the file layout may have changed"]
    problems = []
    for key in ("cveID", "dateAdded"):
        missing = sum(1 for v in items[:50] if key not in v)
        if missing:
            checked = min(50, len(items))
            problems.append(f"'{key}' missing in {missing} of the first {checked} entries")
    return problems
# [/snip]


def check_epss(path) -> list:
    """Problems with an EPSS CSV (plain or .gz): columns, number format and ranges."""
    path = Path(path)
    opener = gzip.open if path.suffix == ".gz" else open
    try:
        with opener(path, "rt", encoding="utf-8") as fh:
            rows = csv.DictReader(line for line in fh if not line.startswith("#"))
            cols = rows.fieldnames or []
            need = {"cve", "epss", "percentile"} - set(cols)
            if need:
                return [f"missing columns {sorted(need)}; found {cols}"]
            for n, r in enumerate(rows, start=1):
                if n > 50:
                    break
                try:
                    ok = 0 <= float(r["epss"]) <= 1 and 0 <= float(r["percentile"]) <= 1
                except ValueError:
                    ok = False
                if not ok:
                    return [f"row {n}: scores are not numbers between 0 and 1: {dict(r)}"]
    except OSError as err:
        return [f"cannot read file: {err}"]
    return []
