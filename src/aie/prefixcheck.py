"""Find where two requests stop being identical: a cache can only reuse the shared prefix."""
import json


# [snip:diff]
def first_difference(a: dict, b: dict) -> dict:
    """Compare two Converse-style requests in the order the model reads them.

    Order: tools, system, messages. Returns where they first differ, or None if identical.
    """
    for part in ("toolConfig", "system", "messages"):
        x = json.dumps(a.get(part), sort_keys=False, ensure_ascii=False)
        y = json.dumps(b.get(part), sort_keys=False, ensure_ascii=False)
        if x != y:
            at = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
            return {"part": part, "at_char": at, "a": x[max(0, at - 12):at + 20],
                    "b": y[max(0, at - 12):at + 20]}
    return None
# [/snip]
