"""Build, check and size a supervised fine-tuning (SFT) dataset. Offline, no model.

SageMaker AI's documented SFT format is JSONL with either {"messages": [...]} or
{"system", "prompt", "completion"}. We use the first. The SAME system prompt must be used when the
tuned model is called later, or the model sees a different task from the one it learned.
"""
import hashlib
import json
import re
from pathlib import Path

SYSTEM = ("You read one vulnerability description and reply with JSON only, with the keys "
          "attack_vector (network, adjacent, local, physical or unknown), needs_login (yes, no "
          "or unknown) and impact (a list).")
VECTOR_WORDS = {"N": "network", "A": "adjacent", "L": "local", "P": "physical"}
LOGIN_WORDS = {"N": "no", "L": "yes", "H": "yes"}


# [snip:record]
def to_record(text: str, attack_vector: str, needs_login: str, impact: list = None) -> dict:
    answer = {"attack_vector": attack_vector, "needs_login": needs_login}
    if impact is not None:
        answer["impact"] = impact
    return {"messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": text},
                         {"role": "assistant", "content": json.dumps(answer, sort_keys=True)}]}
# [/snip]


def parse_vector(vector: str):
    """From 'CVSS:3.1/AV:N/AC:L/PR:N/...' take attack vector and login need, or None."""
    parts = dict(p.split(":", 1) for p in (vector or "").split("/")[1:] if ":" in p)
    if parts.get("AV") in VECTOR_WORDS and parts.get("PR") in LOGIN_WORDS:
        return VECTOR_WORDS[parts["AV"]], LOGIN_WORDS[parts["PR"]]
    return None


def from_cve_record(rec: dict):
    """A training record from a loaded CVE record (aie.data.load_cve_record), or None."""
    vector = (rec.get("cvss") or {}).get("vector")
    labels = parse_vector(vector)
    if not labels or not rec.get("description"):
        return None
    return to_record(rec["description"], labels[0], labels[1])


# [snip:check]
def check_record(rec: dict) -> list:
    problems = []
    msgs = rec.get("messages")
    if not isinstance(msgs, list) or len(msgs) < 2:
        return ["messages must be a list with at least a user and an assistant message"]
    roles = [m.get("role") for m in msgs]
    if "system" in roles and roles.index("system") != 0:
        problems.append("a system message must come first")
    if roles[-1] != "assistant":
        problems.append("the last message must be the assistant's answer")
    try:
        answer = json.loads(msgs[-1]["content"])
        if answer.get("attack_vector") not in {*VECTOR_WORDS.values(), "unknown"}:
            problems.append("attack_vector is not one of the allowed words")
        if answer.get("needs_login") not in ("yes", "no", "unknown"):
            problems.append("needs_login is not yes, no or unknown")
    except (ValueError, AttributeError):
        problems.append("the assistant message is not valid JSON")
    return problems
# [/snip]


def split_by_id(ids: list, val_ratio: float = 0.1, seed: str = "sft") -> tuple:
    """Stable split: an id goes to validation if its hash falls in the lowest val_ratio."""
    def bucket(i):
        return int(hashlib.sha256(f"{seed}:{i}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    val = [i for i in ids if bucket(i) < val_ratio]
    train = [i for i in ids if bucket(i) >= val_ratio]
    return train, val


# [snip:overlap]
def words(text: str) -> set:
    return set(re.findall(r"[a-z0-9']+", text.lower()))


def overlap_report(train_texts: list, test_texts: list, threshold: float = 0.8) -> dict:
    """How many test texts have a training text that shares at least `threshold` of its words."""
    train_sets = [words(t) for t in train_texts]
    near = 0
    for text in test_texts:
        w = words(text)
        if any(len(w & s) / len(w | s) >= threshold for s in train_sets):
            near += 1
    return {"test": len(test_texts), "with_near_copy": near,
            "share": near / len(test_texts) if test_texts else 0.0}
# [/snip]


def estimate_tokens(text: str) -> int:
    """A rough count: about 1.3 tokens per English word. The real count depends on the model."""
    return max(1, round(len(text.split()) * 1.3))


def training_tokens(records: list, epochs: int) -> int:
    per_pass = sum(estimate_tokens(m["content"]) for r in records for m in r["messages"])
    return per_pass * epochs


def write_jsonl(records: list, path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")
