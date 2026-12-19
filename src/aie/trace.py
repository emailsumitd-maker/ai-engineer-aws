"""Print an agent's messages one per line. Works on LangChain messages or any look-alike."""


def _text(content) -> str:
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        if isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
        elif isinstance(block, str):
            parts.append(block)
    return " ".join(parts)


# [snip:describe]
def describe(messages: list, width: int = 110) -> list:
    lines = []
    for i, m in enumerate(messages):
        kind = getattr(m, "type", "?")
        text = _text(getattr(m, "content", "")).replace("\n", " ")
        calls = getattr(m, "tool_calls", None) or []
        if kind == "ai" and calls:
            asks = ", ".join(f"{c['name']}({c['args']})" for c in calls)
            lines.append(f"{i:>2} AI   asks for: {asks}"[:width])
        elif kind == "tool":
            lines.append(f"{i:>2} TOOL {getattr(m, 'name', '?')}: {text}"[:width])
        else:
            lines.append(f"{i:>2} {kind.upper():<4} {text}"[:width])
    return lines
# [/snip]


def print_trace(messages: list) -> None:
    print("\n".join(describe(messages)))
