"""A search tool for LangChain agents. The user's role is fixed by code, never by the model."""
from langchain_core.tools import tool

from .access import access_filter, assert_no_leak
from .rag_answer import format_context, quarantine
from .retrieval import hybrid_search


def make_search_tool(vec, kw, role: str, k: int = 4):
    """Return (tool, retrieved) where `retrieved` collects every chunk the agent was shown.

    The tool's argument list contains only the query: the model cannot choose the role or the
    filter. `retrieved` is what check_citations compares the final answer with.
    """
    retrieved = []

    # [snip:tool]
    @tool
    def search_notes(query: str) -> str:
        """Search the security knowledge notes. Pass a short question or keywords.
        Returns passages, each labelled with a chunk id like SYN-009#0 that you must cite."""
        hits = hybrid_search(vec, kw, query, k=k, flt=access_filter(role))
        assert_no_leak(hits, role)
        clean, withheld = quarantine(hits)
        retrieved.extend(c for c in clean if c.id not in {r.id for r in retrieved})
        note = (f"\n({len(withheld)} passage(s) withheld: they contained instruction-like text)"
                if withheld else "")
        return format_context(clean) + note
    # [/snip]

    return search_notes, retrieved
