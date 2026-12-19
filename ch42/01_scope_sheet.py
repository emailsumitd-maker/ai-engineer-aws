"""Check a scoping sheet. Runs offline. The example customer is FICTIONAL.

    uv run python ch42/01_scope_sheet.py                   (the example)
    uv run python ch42/01_scope_sheet.py my_customer.yaml  (your own copy)
Then it checks a vague sheet, to show what the checker refuses.
"""
import sys

from aie.scope import check_scope, load

path = sys.argv[1] if len(sys.argv) > 1 else "docs/scope_example.yaml"
verdict = check_scope(load(path))
print(f"{path}: {len(verdict['errors'])} errors, {len(verdict['warnings'])} warnings")

vague = {"customer": "Big Co", "owner": "IT", "decision": "Improve efficiency",
         "users": "everyone", "volume_per_day": "a lot", "minutes_per_item_today": 10,
         "baseline_source": "my estimate",
         "success_metric": {"name": "speed", "target": "much faster"},
         "allowed_actions": ["read", "send"], "forbidden_actions": [],
         "data_sources": [{"name": "customer records", "sensitivity": "regulated"}],
         "hosting": {}, "failure_cost": "unknown"}
print("\na vague sheet:")
result = check_scope(vague)
for kind in ("errors", "warnings"):
    for line in result[kind]:
        print(f"  {kind[:-1]:<8} {line}")
