"""A release record: exactly what went to production, in one small JSON file.

When something goes wrong at 2 a.m. you need to know which code, which model, which guardrail
version and which evaluation result were live. The record is written by the pipeline and kept
as an artifact (and in the container image tag), so "what changed since the last good one?"
is a diff of two files.
"""
import json
import re
import time
from pathlib import Path

REQUIRED = ("git_sha", "image_tag", "models", "guardrail_version", "eval", "created")


def build_manifest(git_sha: str, models: dict, guardrail_version: str, eval_result: dict,
                   gate: dict, clock=time.time) -> dict:
    n = len(eval_result["correct"])
    right = sum(eval_result["correct"].values())
    return {
        "git_sha": git_sha, "image_tag": git_sha[:12],
        "models": dict(models), "guardrail_version": guardrail_version,
        "eval": {"system": eval_result["name"], "cases": n, "all_fields_right": right,
                 "gate_passed": bool(gate["passed"]), "gate_p": round(gate["p"], 4)},
        "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(clock())),
    }


# [snip:manifest]
def check_manifest(m: dict) -> list:
    """A release is allowed only when every field is real."""
    problems = [f"missing {k}" for k in REQUIRED if not m.get(k)]
    if m.get("git_sha") and not re.fullmatch(r"[0-9a-f]{40}", m["git_sha"]):
        problems.append("git_sha must be a full 40-character commit id")
    if m.get("guardrail_version") in ("DRAFT", "", None):
        problems.append("guardrail_version must be a numbered version, not DRAFT")
    if not all(m.get("models", {}).values()) or not m.get("models"):
        problems.append("every model id must be filled in")
    if not m.get("eval", {}).get("gate_passed"):
        problems.append("the evaluation gate did not pass")
    return problems
# [/snip]


# [snip:diff]
def diff(old: dict, new: dict) -> dict:
    """What differs between two releases (nested keys are joined with a dot)."""
    def flat(d, prefix=""):
        out = {}
        for k, v in d.items():
            out.update(flat(v, f"{prefix}{k}.") if isinstance(v, dict) else {f"{prefix}{k}": v})
        return out
    a, b = flat(old), flat(new)
    return {k: (a.get(k), b.get(k)) for k in sorted(set(a) | set(b))
            if a.get(k) != b.get(k) and k != "created"}
# [/snip]


def save(m: dict, path) -> None:
    Path(path).write_text(json.dumps(m, indent=1, sort_keys=True), encoding="utf-8")
