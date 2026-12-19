"""Build Converse image and document blocks safely. Pure functions: easy to test offline."""
import re
from pathlib import Path

IMAGE_FORMATS = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".gif": "gif", ".webp": "webp"}
DOC_FORMATS = {".pdf": "pdf", ".csv": "csv", ".doc": "doc", ".docx": "docx", ".xls": "xls",
               ".xlsx": "xlsx", ".html": "html", ".txt": "txt", ".md": "md"}
MAX_BYTES = 4_500_000  # a conservative course limit; each model documents its own limits


class FileRefused(ValueError):
    """The file cannot be sent. The message says why."""


def _read(path: Path, formats: dict, kind: str) -> tuple:
    fmt = formats.get(path.suffix.lower())
    if fmt is None:
        raise FileRefused(f"{path.name}: {kind} type '{path.suffix}' is not supported "
                          f"(allowed: {', '.join(sorted(formats))}).")
    size = path.stat().st_size
    if size > MAX_BYTES:
        raise FileRefused(f"{path.name}: {size:,} bytes is over the course limit of {MAX_BYTES:,}.")
    return fmt, path.read_bytes()


def image_block(path) -> dict:
    fmt, data = _read(Path(path), IMAGE_FORMATS, "image")
    return {"image": {"format": fmt, "source": {"bytes": data}}}


# [snip:name]
def safe_doc_name(name: str) -> str:
    """A neutral document name. The API warns that the name can be read as instructions."""
    stem = Path(name).stem
    cleaned = re.sub(r"[^A-Za-z0-9\-()\[\] ]", " ", stem)   # only characters the API allows
    cleaned = re.sub(r" {2,}", " ", cleaned).strip()          # never two spaces in a row
    return cleaned[:60] or "Document"
# [/snip]


def document_block(path, name: str = "Document") -> dict:
    """A document block. The name is neutral by default: the file's own name is never sent.

    The model reads a document only alongside a text block in the same message.
    """
    p = Path(path)
    fmt, data = _read(p, DOC_FORMATS, "document")
    return {"document": {"format": fmt, "name": safe_doc_name(name), "source": {"bytes": data}}}


# [snip:message]
def user_message(question: str, *blocks: dict) -> dict:
    """One user message: the files first, then the question that says what to do with them."""
    return {"role": "user", "content": [*blocks, {"text": question}]}
# [/snip]
