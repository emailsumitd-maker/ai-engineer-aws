"""Check a Converse message list the way the service does, before you send it."""


# [snip:check]
def check_messages(messages: list) -> list:
    """Return problems that make Bedrock reject a tool conversation (empty list = fine)."""
    problems, pending = [], set()
    for i, m in enumerate(messages):
        role = m.get("role")
        if i == 0 and role != "user":
            problems.append("message 1 must be from the user")
        if i and role == messages[i - 1].get("role"):
            problems.append(f"message {i + 1}: two '{role}' messages in a row")
        uses = {b["toolUse"]["toolUseId"] for b in m["content"] if "toolUse" in b}
        results = {b["toolResult"]["toolUseId"] for b in m["content"] if "toolResult" in b}
        if pending and role == "user" and results != pending:
            got, want = ",".join(sorted(results)), ",".join(sorted(pending))
            problems.append(f"message {i + 1}: results for [{got}] but requests were [{want}]; "
                            "answer all in one message")
        if pending and role == "user" and not results:
            problems.append(f"message {i + 1}: a tool request was never answered")
        pending = uses if role == "assistant" else set()
    return problems
# [/snip]
