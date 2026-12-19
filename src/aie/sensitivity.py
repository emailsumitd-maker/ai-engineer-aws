"""A rough first label for how sensitive a piece of text is, from patterns alone."""
import re

# [snip:rules]
CONFIDENTIAL = {
    "key-shaped string": r"\b(AKIA|ASIA)[A-Z0-9]{16}\b",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "password assignment": r"(?i)\b(password|passwd|secret)\s*[=:]\s*\S+",
    "marked confidential": r"(?i)\bconfidential\b|\bdo not distribute\b",
}
INTERNAL = {
    "email address": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "private IP address": r"\b(10|192\.168|172\.(1[6-9]|2\d|3[01]))(\.\d{1,3}){2,3}\b",
    "internal host name": r"\b[\w-]+\.(corp|internal|local)\b",
}


def level_of(text: str) -> tuple:
    """Return (level, reasons). The first matching group decides; no match means 'public'."""
    for level, rules in (("confidential", CONFIDENTIAL), ("internal", INTERNAL)):
        reasons = [name for name, pattern in rules.items() if re.search(pattern, text)]
        if reasons:
            return level, reasons
    return "public", []
# [/snip]
