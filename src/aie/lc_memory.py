"""Trim an agent's message history by whole conversational turns. Keeps tool pairs intact."""


# [snip:trim]
def trim_by_turns(messages: list, keep_turns: int = 3) -> list:
    """Keep the first message plus everything from the last `keep_turns` human messages on.

    A turn = one human message and everything the agent did to answer it (model steps and
    tool results), so a tool request and its result are never separated.
    """
    humans = [i for i, m in enumerate(messages) if getattr(m, "type", "") == "human"]
    if len(humans) <= keep_turns:
        return list(messages)
    start = humans[-keep_turns]
    head = messages[:1]  # the first message, often the task or a pinned instruction
    return head + list(messages[start:]) if start > 0 else list(messages)
# [/snip]
