"""Small, tested helpers that keep the context window lean."""
import json


def approx_tokens(value) -> int:
    """Rough size (about 4 characters per token). For real counts read reply['usage']."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return max(1, len(text) // 4)


# [snip:trim]
def keep_fields(record: dict, fields: tuple) -> dict:
    """Return only the named fields, so a tool result carries what the task needs."""
    return {k: record[k] for k in fields if k in record and record[k] not in (None, "", [])}


def drop_old_rounds(messages: list, max_tokens: int, keep_rounds: int = 2) -> list:
    """Remove the oldest (assistant, user) message pairs until the history fits.

    Always keeps the first user message and the last `keep_rounds` pairs. A tool request
    and its result sit in one pair, so the tool-use / tool-result pairing stays valid.
    """
    msgs = list(messages)
    while approx_tokens(msgs) > max_tokens and len(msgs) > 1 + 2 * keep_rounds:
        del msgs[1:3]
    return msgs
# [/snip]
