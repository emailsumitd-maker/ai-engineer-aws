"""Three Bedrock cost levers as small, testable functions: caching, batch files, usage reports.

Prices are ALWAYS arguments. Nothing here knows a real price; read yours from the pricing page.
"""
import json


# [snip:cachemath]
def cache_saving(prefix_tokens: int, calls: int, *, rate_in: float, rate_write: float,
                 rate_read: float) -> dict:
    """Cost of `calls` requests that share a `prefix_tokens` prefix, with and without caching.

    Assumes every call after the first lands inside the cache lifetime and hits.
    Rates are money per token. The first call writes the cache; later ones read it.
    """
    plain = calls * prefix_tokens * rate_in
    cached = prefix_tokens * rate_write + (calls - 1) * prefix_tokens * rate_read
    return {"plain": plain, "cached": cached, "saving": plain - cached,
            "saving_pct": 0.0 if plain == 0 else 100 * (plain - cached) / plain}
# [/snip]


def break_even_calls(*, rate_in: float, rate_write: float, rate_read: float) -> int:
    """Smallest number of calls for which caching costs no more than not caching."""
    if rate_read >= rate_in:
        raise ValueError("Caching never pays when reads cost as much as normal input.")
    n = 1
    while rate_write + (n - 1) * rate_read > n * rate_in:
        n += 1
    return n


def with_cache_point(system_text: str) -> list:
    """A Converse `system` list whose fixed text is marked as a cache checkpoint."""
    return [{"text": system_text}, {"cachePoint": {"type": "default"}}]


# [snip:usage]
def cache_report(usage: dict) -> dict:
    """Read a Converse `usage` block. `inputTokens` EXCLUDES cached tokens, so add them back."""
    fresh = usage.get("inputTokens", 0)
    read = usage.get("cacheReadInputTokens", 0)
    write = usage.get("cacheWriteInputTokens", 0)
    total = fresh + read + write
    return {"total_input": total, "cache_read": read, "cache_write": write,
            "hit_share": 0.0 if total == 0 else read / total}
# [/snip]


# [snip:batch]
def batch_lines(prompts: dict, *, system: str = "", max_tokens: int = 400) -> list:
    """JSONL lines for a Bedrock batch job using Converse-style bodies.

    `prompts` maps a record id to the user text. Output order is NOT guaranteed to match the
    input order, so the record id is how you match each answer back to its question.
    """
    lines = []
    for rid, text in prompts.items():
        body = {"messages": [{"role": "user", "content": [{"text": text}]}],
                "inferenceConfig": {"maxTokens": max_tokens}}
        if system:
            body["system"] = [{"text": system}]
        lines.append(json.dumps({"recordId": str(rid), "modelInput": body}, ensure_ascii=False))
    return lines
# [/snip]
