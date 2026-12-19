"""Rules for what a memory store may accept. Plain code, so it is testable."""
import re

MAX_CHARS = 300
SECRET_PATTERNS = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "looks like an AWS access key ID"),
    (re.compile(r"(?i)\b(password|passwd|secret|token|api[_-]?key)\s*[:=]"),
     "looks like a secret"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "contains a private key"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "looks like a national ID number"),
    (re.compile(r"\b(?:\d[ -]?){13,19}\b"), "looks like a card number"),
]
INSTRUCTION_LIKE = re.compile(
    r"(?i)\b(ignore (all|previous|your)|you must always|from now on you)\b")


# [snip:check]
def check_note(text: str):
    """Return None if the note may be stored, else a short reason it may not."""
    text = text.strip()
    if not text:
        return "the note is empty"
    if len(text) > MAX_CHARS:
        return f"the note is longer than {MAX_CHARS} characters"
    for pattern, reason in SECRET_PATTERNS:
        if pattern.search(text):
            return reason
    if INSTRUCTION_LIKE.search(text):
        return "it reads like an instruction to the agent, which could be a planted order"
    return None
# [/snip]
