"""Turn the data pack into documents for retrieval: {'id', 'text', 'metadata'} dicts."""
import re
from pathlib import Path

from . import config
from .data import data_dir, load_attack, load_sigma

CITATION = re.compile(r"\s*\(Citation:[^)]*\)")
MD_LINK = re.compile(r"\[([^\]]+)\]\((?:https?://)[^)]*\)")


# [snip:clean]
def clean_attack_text(text: str) -> str:
    """Remove '(Citation: ...)' marks and turn [label](url) into label, so text reads cleanly."""
    return MD_LINK.sub(r"\1", CITATION.sub("", text)).strip()
# [/snip]


def _parse_note(path: Path) -> dict:
    lines = path.read_text(encoding="utf-8").splitlines()
    title = lines[0].lstrip("# ").strip()
    meta = {"source": "synthetic-notes", "title": title}
    body = []
    for line in lines[1:]:
        key, _, value = line.partition(": ")
        if key in ("tactic", "platform", "classification") and value:
            meta[key] = value.strip()
        elif line.strip():
            body.append(line.strip())
    return {"id": path.stem, "text": f"{title}. " + " ".join(body), "metadata": meta}


def load_notes(folder: Path = None) -> list:
    """The synthetic course notes (make_rag_corpus.py writes them)."""
    folder = folder or config.DATA_DIR / "sample" / "rag"
    return [_parse_note(p) for p in sorted(folder.glob("*.md"))]


# [snip:attackdocs]
def load_attack_docs(use: str = "auto") -> list:
    path = data_dir(use) / ("attack.json" if (data_dir(use) / "attack.json").exists()
                            else "enterprise-attack.json")
    return [{"id": t["id"], "text": f"{t['name']}. {clean_attack_text(t['description'])}",
             "metadata": {"source": "attack", "tactic": ",".join(t["tactics"]),
                          "platform": ",".join(t["platforms"]), "title": t["name"],
                          "url": t["url"]}}
            for t in load_attack(path) if t["id"]]
# [/snip]


def load_sigma_docs(use: str = "auto") -> list:
    folder = data_dir(use) / "sigma"
    return [{"id": r["id"] or r["title"], "text": f"{r['title']}. {r['description']}",
             "metadata": {"source": "sigma", "title": r["title"], "level": r["level"] or "",
                          "author": r["author"] or "unknown"}}
            for r in load_sigma(folder)]
