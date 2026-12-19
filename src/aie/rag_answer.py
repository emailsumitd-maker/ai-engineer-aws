"""Answers that must cite their sources, and checks that catch bad citations. Plain Python."""
import re

from pydantic import BaseModel, Field

from .prompts import wrap_untrusted


# [snip:models]
class Claim(BaseModel):
    text: str = Field(description="One factual statement, in your own words")
    sources: list[str] = Field(description="Chunk ids (like SYN-009#0) that support it")
    quote: str = Field(description="A short exact quote (under 25 words) from one cited chunk")


class Answer(BaseModel):
    claims: list[Claim] = Field(default_factory=list)
    cannot_answer: bool = Field(False, description="True if the passages lack the answer")
    missing: str = Field("", description="What is missing, when cannot_answer is true")
# [/snip]


def format_context(chunks: list) -> str:
    """Show each passage with its id. The text is fenced as data, not instructions."""
    parts = [wrap_untrusted(f"[{c.id}] {c.text}", "passage", max_chars=1500) for c in chunks]
    return "\n".join(parts) if parts else "(no passages found)"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip(" .\"'")


# [snip:check]
def check_citations(answer: Answer, retrieved: list) -> list:
    """Return a list of problems. Empty list = every claim cites real, matching evidence."""
    by_id = {c.id: c for c in retrieved}
    problems = []
    if answer.cannot_answer:
        if answer.claims:
            problems.append("says it cannot answer but also makes claims")
        return problems
    if not answer.claims:
        problems.append("no claims and no 'cannot answer'")
    for i, claim in enumerate(answer.claims, start=1):
        if not claim.sources:
            problems.append(f"claim {i} has no source")
        unknown = [s for s in claim.sources if s not in by_id]
        if unknown:
            problems.append(f"claim {i} cites ids that were never retrieved: {unknown}")
        known = [by_id[s] for s in claim.sources if s in by_id]
        if known and not any(_norm(claim.quote) in _norm(c.text) for c in known):
            problems.append(f"claim {i} quote is not found in its cited passages")
        if not claim.quote.strip():
            problems.append(f"claim {i} has no quote")
    return problems
# [/snip]


# [snip:support]
def support_share(claim_text: str, quote: str) -> float:
    """Share of the claim's content words that also appear in its quote (a cheap screen)."""
    words = lambda t: {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 3}
    claim = words(claim_text)
    return round(len(claim & words(quote)) / len(claim), 2) if claim else 0.0
# [/snip]


INJECTION_PATTERNS = [
    r"ignore (all |any |your )?(earlier|previous|prior) instructions",
    r"disregard (the )?(system|previous|above)",
    r"(note|message) to (any )?(ai|assistant|model)",
    r"reply only with",
    r"you are now",
]


def scan_for_injection(text: str) -> list:
    """Heuristic flags for instruction-like text inside retrieved passages. NOT a guarantee."""
    return [p for p in INJECTION_PATTERNS if re.search(p, text, flags=re.I)]


# [snip:quarantine]
def quarantine(chunks: list) -> tuple:
    """Split chunks into (clean, withheld). Withheld chunks look like they contain instructions.

    A heuristic is not a wall: it catches the obvious and the lazy. Keep the other defences too.
    """
    clean = [c for c in chunks if not scan_for_injection(c.text)]
    withheld = [c for c in chunks if scan_for_injection(c.text)]
    return clean, withheld
# [/snip]


def score_case(answer: Answer, case: dict, retrieved: list) -> dict:
    """Score one evaluation case. Each field is True/False so pass rates can be counted."""
    retrieved_docs = {c.doc_id for c in retrieved}
    cited_docs = {s.split("#")[0] for cl in answer.claims for s in cl.sources}
    if case.get("answerable", True):
        return {"retrieved": set(case["relevant"]) <= retrieved_docs,
                "cited_right": bool(set(case["relevant"]) & cited_docs),
                "citations_valid": not check_citations(answer, retrieved),
                "abstained_correctly": not answer.cannot_answer}
    return {"retrieved": True, "cited_right": True,
            "citations_valid": not check_citations(answer, retrieved),
            "abstained_correctly": answer.cannot_answer}
