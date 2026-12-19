"""A tiny model of how AWS IAM combines policy statements. Not AWS, and not complete.

Modelled: Effect, Action and Resource with wildcards, 'explicit deny beats allow',
'no matching allow means deny'. NOT modelled: conditions, permission boundaries,
service control policies, resource policies, session policies.
"""
from fnmatch import fnmatchcase


# [snip:evaluate]
def evaluate(statements: list, action: str, resource: str) -> tuple:
    """Return (decision, reason). Explicit deny wins; otherwise one allow is enough."""
    matches = [s for s in statements
               if any(fnmatchcase(action, a) for a in s["Action"])
               and any(fnmatchcase(resource, r) for r in s["Resource"])]
    for s in matches:
        if s["Effect"] == "Deny":
            return "DENY", f"explicit deny ({s.get('Sid', 'unnamed')})"
    for s in matches:
        if s["Effect"] == "Allow":
            return "ALLOW", f"allowed by {s.get('Sid', 'unnamed')}"
    return "DENY", "implicit deny: no statement allows it"
# [/snip]
