"""Load prompt files and fence untrusted text. Prompts are files, not strings in code."""
import re
from pathlib import Path
from string import Template

from . import config

PROMPT_DIR = config.ROOT / "prompts"


def load_prompt(name: str, **variables) -> str:
    """Read prompts/<name>.txt. $variables are filled; unknown ones are left as they are."""
    text = (PROMPT_DIR / f"{name}.txt").read_text(encoding="utf-8")
    return Template(text).safe_substitute(**variables).strip()


# [snip:wrap]
def wrap_untrusted(text: str, tag: str = "evidence", max_chars: int = 4000) -> str:
    """Fence outside text so it reads as data. A closing tag inside it cannot end the fence."""
    clean = str(text)[:max_chars]
    clean = re.sub(rf"</\s*{re.escape(tag)}", f"&lt;/{tag}", clean, flags=re.IGNORECASE)
    return f"<{tag}>\n{clean}\n</{tag}>"
# [/snip]
