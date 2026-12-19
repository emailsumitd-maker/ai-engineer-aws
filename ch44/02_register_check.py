"""Check an agent's one-page register entry. Offline. The example agent is the course project.

    uv run python ch44/02_register_check.py                 (the example, then a weak entry)
    uv run python ch44/02_register_check.py my_agent.yaml
"""
import sys
from datetime import date

from aie.governance import check_register, load_register

path = sys.argv[1] if len(sys.argv) > 1 else "docs/ai_register_example.yaml"
today = date(2026, 12, 19)
v = check_register(load_register(path), today)
print(f"{path}: {len(v['errors'])} errors, {len(v['warnings'])} warnings")

weak = {"name": "Helper bot", "purpose": "Answers questions", "owner": "IT", "users": "everyone",
        "model": "whatever is cheapest", "data_classes": ["personal"], "may_change": ["send_email"],
        "human_oversight": "", "known_limits": "none", "evaluation": {"date": "2026-02-01"},
        "last_review": "2026-02-01", "next_review": "2026-08-01", "incident_contact": "IT"}
print("\na weak entry (made up):")
v = check_register(weak, today)
for kind in ("errors", "warnings"):
    for line in v[kind]:
        print(f"  {kind[:-1]:<8} {line}")
