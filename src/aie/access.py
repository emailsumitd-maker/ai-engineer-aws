"""Turn who the user is into a metadata filter. Code builds the filter, never the model."""

LEVELS = ("public", "internal", "restricted")          # lowest to highest
ROLE_LEVEL = {"guest": "public", "analyst": "internal", "lead": "restricted"}


# [snip:access]
def allowed_classifications(role: str) -> list:
    """Every classification this role may read. Unknown roles get the lowest level only."""
    top = LEVELS.index(ROLE_LEVEL.get(role, "public"))
    return list(LEVELS[:top + 1])


def access_filter(role: str, extra: dict = None) -> dict:
    """Metadata filter for a search. `extra` is merged in; it can never widen access."""
    flt = dict(extra or {})
    flt["classification"] = allowed_classifications(role)
    return flt


def assert_no_leak(chunks: list, role: str) -> None:
    """Raise if any retrieved chunk is above the role's level (use in tests and in production)."""
    allowed = set(allowed_classifications(role))
    for c in chunks:
        label = c.metadata.get("classification", "restricted")   # unlabelled = most restricted
        if label not in allowed:
            raise PermissionError(f"{c.id} is {label!r}, role {role!r} may not read it")
# [/snip]
