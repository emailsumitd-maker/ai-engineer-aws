# the field names (operations, paths, mode) are from the overview page;
# the operation names "read" and "write" are my assumption. CHECK the permissions docs.
permissions = [
    {"operations": ["write"], "paths": ["/briefing.md"], "mode": "allow"},
    {"operations": ["write"], "paths": ["/**"], "mode": "deny"},   # first match wins
]
# agent = create_deep_agent(..., permissions=permissions)
