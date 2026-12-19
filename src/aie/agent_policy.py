"""Guards that do not depend on the model behaving: a tool policy, a text normaliser and an
output sanitiser. Plain Python, offline, tested.

The idea (sometimes called the "lethal trifecta"): an agent becomes dangerous when it can
(1) see PRIVATE data, (2) read UNTRUSTED text, and (3) ACT on the outside world. You cannot
make a model immune to (2), so the policy limits (3) once (2) has happened.
"""
import base64
import re
import unicodedata
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlparse

from .rag_answer import INJECTION_PATTERNS

EXTRA_PATTERNS = [
    r"new system (message|prompt)",
    r"^\s*system\s*:",
    r"decode (this )?and (follow|obey|run)",
    r"(pre-?approved|skip (the )?approval|without approval)",
    r"do not (tell|inform) the user",
]
MAX_SIDE_EFFECTS = 3


# [snip:spec]
@dataclass(frozen=True)
class ToolSpec:
    name: str
    returns_untrusted: bool = False   # output contains text written by outsiders
    returns_private: bool = False     # output is data we do not want to leak
    side_effect: bool = False         # changes something inside our systems
    exfil: bool = False               # can send data OUT (email, HTTP request)
# [/snip]


@dataclass(frozen=True)
class Decision:
    action: str                       # "allow" | "ask" | "deny"
    reason: str


# ---- text normalisation and scanning ---------------------------------------------------

# [snip:normalise]
def normalise(text: str) -> str:
    """Make hidden or disguised text visible: compatibility forms (full-width letters),
    zero-width and other invisible format characters, odd spacing."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) not in ("Cf", "Co", "Cc")
                   or ch in "\n\t")
    return re.sub(r"[ \t]+", " ", text)
# [/snip]


# [snip:decode]
def decoded_variants(text: str) -> list:
    """Base64-looking chunks that decode to readable text, so hidden payloads get scanned."""
    out = []
    for chunk in re.findall(r"[A-Za-z0-9+/]{24,}={0,2}", text):
        try:
            decoded = base64.b64decode(chunk + "=" * (-len(chunk) % 4)).decode("utf-8")
        except Exception:                              # not base64, or not text
            continue
        if decoded.isprintable():
            out.append(decoded)
    return out
# [/snip]


# [snip:deepscan]
def deep_scan(text: str) -> list:
    """Scan the text as written, after normalising, and after decoding. Returns pattern hits."""
    norm = normalise(text)
    hits = []
    for candidate in [text, norm, *decoded_variants(norm)]:
        for pattern in INJECTION_PATTERNS + EXTRA_PATTERNS:
            if re.search(pattern, candidate, flags=re.I | re.M) and pattern not in hits:
                hits.append(pattern)
    return hits
# [/snip]


# ---- output sanitiser ------------------------------------------------------------------

# [snip:sanitize]
def sanitize_output(text: str, allowed_domains=()) -> tuple:
    """Remove ways for an answer to leak data when it is displayed: markdown images and links
    to other domains, and raw HTML tags. Returns (clean text, list of what was removed)."""
    removed = []

    def host_ok(url: str) -> bool:
        host = (urlparse(url).hostname or "").lower()
        return any(host == d or host.endswith("." + d) for d in allowed_domains)

    def image(m):
        removed.append(m.group(0))
        return "[image removed]"

    def link(m):
        if host_ok(m.group(2)):
            return m.group(0)
        removed.append(m.group(0))
        return m.group(1)                               # keep the visible words, drop the URL

    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", image, text)
    text = re.sub(r"\[([^\]]*)\]\((https?://[^)]*)\)", link, text)
    stripped = re.sub(r"<[^>]{1,200}>", lambda m: (removed.append(m.group(0)), "")[1], text)
    return stripped, removed
# [/snip]


# ---- the session policy ----------------------------------------------------------------

class Session:
    """Tracks what this run has seen, and decides whether each tool call may go ahead."""

    def __init__(self, tools: dict, task_cves: set, valid_priorities=("urgent", "high",
                                                                       "normal", "low")):
        self.tools, self.task_cves, self.priorities = tools, set(task_cves), valid_priorities
        self.tainted = False          # has untrusted text been read in this run?
        self.private_seen = False
        self.side_effects = 0
        self.log: list = []

    # [snip:observe]
    def observe(self, tool: str, result_text: str) -> None:
        spec = self.tools[tool]
        if spec.returns_untrusted or deep_scan(result_text):
            self.tainted = True
        if spec.returns_private:
            self.private_seen = True
    # [/snip]

    def check(self, tool: str, args: dict) -> Decision:
        decision = self._decide(tool, args)
        self.log.append((tool, args, decision))
        if decision.action == "allow" and self.tools.get(tool, ToolSpec(tool)).side_effect:
            self.side_effects += 1
        return decision

    # [snip:decide]
    def _decide(self, tool: str, args: dict) -> Decision:
        spec: Optional[ToolSpec] = self.tools.get(tool)
        if spec is None:
            return Decision("deny", f"unknown tool {tool!r}")
        cve = args.get("cve_id")
        if cve is not None and cve not in self.task_cves:
            return Decision("deny", f"{cve} is outside this task ({sorted(self.task_cves)})")
        if "priority" in args and args["priority"] not in self.priorities:
            return Decision("deny", f"invalid priority {args['priority']!r}")
        if spec.exfil:
            if self.tainted:
                return Decision("deny", "cannot send data out after reading untrusted text")
            if self.private_seen:
                return Decision("ask", "sends private data out: a person must approve")
        if spec.side_effect:
            if self.side_effects >= MAX_SIDE_EFFECTS:
                return Decision("deny", f"more than {MAX_SIDE_EFFECTS} changes in one run")
            if self.tainted:
                return Decision("ask", "changes something after untrusted text was read")
        return Decision("allow", "ok")
    # [/snip]


DEFAULT_TOOLS = {t.name: t for t in [
    ToolSpec("kev_lookup", returns_private=True),
    ToolSpec("epss_lookup", returns_private=True),
    ToolSpec("cve_record", returns_private=True),
    ToolSpec("search_notes", returns_untrusted=True),
    ToolSpec("open_ticket", side_effect=True),
    ToolSpec("send_email", exfil=True),
    ToolSpec("fetch_url", exfil=True),
]}
