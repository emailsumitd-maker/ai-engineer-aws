"""Show which model each class of data may use. Offline: no model is called."""
from aie.providers import DEFAULT_POLICY, parse_spec

for level in ("public", "internal", "confidential"):
    route = DEFAULT_POLICY.pick(level)
    spec = parse_spec(route.spec)
    print(f"{level:<12} -> {route.spec:<19} [{spec.provider}] {route.why}")

try:
    DEFAULT_POLICY.pick("confidential", needs_tools=True, tool_capable={"bedrock:smart"})
except LookupError as err:
    print("\nfails closed:", err)
