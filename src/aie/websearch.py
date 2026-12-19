"""Web search for agents: parse results, keep trusted domains, fence the text, check citations.

Everything here is plain Python and runs offline. The real search client (Tavily) is only
created inside `make_search_tool`, from a key in YOUR environment.
"""
import json
import os
from urllib.parse import urlparse

from pydantic import BaseModel, Field

from .prompts import wrap_untrusted

DOCS_DOMAINS = ["docs.aws.amazon.com", "docs.langchain.com", "python.langchain.com"]
KEY_NAME = "TAVILY_API_KEY"


# [snip:models]
class Hit(BaseModel):
    title: str
    url: str
    snippet: str = Field(max_length=400)


class SearchAnswer(BaseModel):
    """What the search agent must return."""

    answer: str = Field(max_length=600, description="Plain-language answer, from the sources")
    sources: list[str] = Field(description="URLs returned by the search tool, and only those")
    not_found: bool = Field(description="True if the sources do not answer the question")
# [/snip]


# [snip:parse]
def parse_results(raw) -> list:
    """Turn the search tool's output (JSON text or a dict) into clean, unique hits."""
    data = json.loads(raw) if isinstance(raw, str) else raw
    hits, seen = [], set()
    for item in (data or {}).get("results", []):
        url = str(item.get("url", ""))
        if urlparse(url).scheme not in ("http", "https") or url in seen:
            continue
        seen.add(url)
        hits.append(Hit(title=str(item.get("title", ""))[:120], url=url,
                        snippet=str(item.get("content", ""))[:400]))
    return hits
# [/snip]


# [snip:host]
def host_allowed(url: str, domains) -> bool:
    """True if the URL's host is one of the domains or a sub-domain of one."""
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in domains)
# [/snip]


def keep_domains(hits: list, domains) -> list:
    return [h for h in hits if host_allowed(h.url, domains)]


# [snip:fence]
def format_for_model(hits: list) -> str:
    """Numbered, fenced results. Web text is DATA: it must never read as instructions."""
    if not hits:
        return "No results."
    blocks = [f"[{i}] {h.title}\nURL: {h.url}\n" + wrap_untrusted(h.snippet, "web_text", 400)
              for i, h in enumerate(hits, start=1)]
    return "\n\n".join(blocks)
# [/snip]


# [snip:cite]
def check_citations(answer: SearchAnswer, seen_urls) -> list:
    """Problems with an answer's sources, compared with URLs the tool really returned."""
    problems = []
    if not answer.not_found and not answer.sources:
        problems.append("an answer with no sources")
    for url in answer.sources:
        if url not in set(seen_urls):
            problems.append(f"cites a URL the search never returned: {url}")
    return problems
# [/snip]


def require_key() -> str:
    """The key must be in your own environment (.env). Never print it, never paste it in chat."""
    key = os.getenv(KEY_NAME, "").strip()
    if not key:
        raise RuntimeError(
            f"{KEY_NAME} is not set. Create a key in your own Tavily account and put "
            f"{KEY_NAME}=... in your .env file. Do not paste it into chat or commit it.")
    return key


def make_search_tool(domains=None, *, client=None, seen=None, max_results=5):
    """A LangChain tool `search_docs(query)`. `client` is any function(query) -> raw results.

    `seen` is a list that collects every URL returned, for the citation check afterwards.
    """
    from langchain.tools import tool  # imported here so the rest of the module needs no LangChain

    domains = list(domains or DOCS_DOMAINS)
    seen = seen if seen is not None else []
    if client is None:
        require_key()
        from langchain_tavily import TavilySearch
        engine = TavilySearch(max_results=max_results, include_domains=domains)
        client = lambda q: engine.invoke({"query": q})  # noqa: E731

    @tool
    def search_docs(query: str) -> str:
        """Search the official documentation sites and return numbered results with URLs.
        Use short, specific queries. Cite only URLs this tool returned."""
        hits = keep_domains(parse_results(client(query)), domains)
        seen.extend(h.url for h in hits)
        return format_for_model(hits)

    return search_docs
