"""Check the guardrail description on your computer before deploying it. Runs offline.

Prints the settings as a table, then shows that mistakes are caught: a made-up PII type, a
wrong strength and a name with a space in it.
"""
import copy

from aie.guardrail_spec import SPEC, validate_spec

print(f"guardrail '{SPEC['name']}' - problems found: {validate_spec(SPEC) or 'none'}\n")
print("content filters (input / output strength)")
for f in SPEC["content_filters"]:
    print(f"  {f['type']:<14} {f['input']:<7} {f['output']}")
print("\nsensitive information")
for p in SPEC["pii"]:
    print(f"  {p['type']:<16} {p['action']}")
print("\ndenied topics:", ", ".join(t["name"] for t in SPEC["topics"]))
print("blocked words:", ", ".join(SPEC["words"]))

broken = copy.deepcopy(SPEC)
broken["name"] = "my guardrail"
broken["pii"].append({"type": "SHOE_SIZE", "action": "BLOCK"})
broken["content_filters"][0]["input"] = "EXTREME"
print("\nthree deliberate mistakes:")
for problem in validate_spec(broken):
    print("  -", problem)
