"""Two ways to combine a metadata filter with a similarity search, side by side."""
from .retrieval import matches


# [snip:post]
def post_filter_search(index, query: str, k: int, flt: dict) -> list:
    """Take the k best matches first, then drop those that fail the filter (can return < k)."""
    best = index.search(query, k=k)               # no filter yet
    return [(chunk, score) for chunk, score in best if matches(chunk.metadata, flt)]
# [/snip]


# [snip:pre]
def pre_filter_search(index, query: str, k: int, flt: dict) -> list:
    """Keep only allowed chunks, then take the k best of those (what a real filter does)."""
    return index.search(query, k=k, flt=flt)
# [/snip]
