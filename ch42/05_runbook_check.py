"""Check a runbook for the sections and for text that still asks someone to fill it in. Offline.

    uv run python ch42/05_runbook_check.py                 (the course runbook, then a bad one)
    uv run python ch42/05_runbook_check.py my_runbook.md
"""
import sys
from pathlib import Path

from aie.readiness import RUNBOOK_SECTIONS, check_runbook

print("a runbook must have these sections:", ", ".join(RUNBOOK_SECTIONS), "\n")
path = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/runbook_cve_triage.md")
print(f"{path}:")
for problem in check_runbook(path.read_text(encoding="utf-8")) or ["no problems found"]:
    print("  -", problem)

bad = "# Runbook\n\n## Purpose\nTBD\n\n## Owners\nCall <name of the shift lead>.\n"
print("\na bad runbook (made up here):")
for problem in check_runbook(bad):
    print("  -", problem)
