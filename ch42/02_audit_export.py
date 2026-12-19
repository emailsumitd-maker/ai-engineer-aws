"""Audit a customer's data export before promising anything. Runs offline on SYNTHETIC data.

    uv run python scripts/make_messy_export.py
    uv run python ch42/02_audit_export.py                      (the practice file)
    uv run python ch42/02_audit_export.py their_file.csv id    (a real one: file, then id column)
"""
import sys

from aie.data_audit import audit_file

path = sys.argv[1] if len(sys.argv) > 1 else "data/sample/tickets_messy.csv"
key = sys.argv[2] if len(sys.argv) > 2 else "ticket_id"
report = audit_file(path, key)
print(f"{path}: {report['rows']} rows, {len(report['columns'])} columns\n")
print(f"{'column':<18}{'empty %':>8}{'distinct':>10}  notes")
for name, info in report["columns"].items():
    notes = []
    if "date_formats" in info:
        notes.append("dates: " + ", ".join(f"{k} x{v}" for k, v in info["date_formats"].items()))
    if "padded_values" in info:
        notes.append(f"{info['padded_values']} values with stray spaces")
    print(f"{name:<18}{info['empty_pct']:>8}{info['distinct']:>10}  {'; '.join(notes)}")
print("\nsensitive items found (cells):", report["sensitive_hits"])
print(f"duplicate ids: {report['duplicate_keys']}")
print("\nPROBLEMS TO RAISE WITH THE CUSTOMER")
for problem in report["problems"]:
    print(" -", problem)
