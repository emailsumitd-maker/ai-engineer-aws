"""Is this project ready to go live? Look for EVIDENCE in the project folder, not promises.

Each check returns (name, passed, detail). They only read files, so they are free and safe to
run in the pipeline. They cannot see your AWS account: a passed check means "the evidence is in
the repository", not "it is deployed".
"""
import re
from pathlib import Path

import yaml

from .guardrail_spec import SPEC, validate_spec
from .scope import check_scope, load as load_scope
from .workflow_check import check_workflow

RUNBOOK_SECTIONS = ("Purpose", "Owners", "How to tell it is broken", "First 15 minutes",
                    "Kill switch", "Rollback", "Data handled", "Contacts")
SECRET = re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
                    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----")
FAKE = ("EXAMPLE", "ABCDEFGH")                       # documented example keys and test strings
SKIP = {".git", ".pytest_cache", ".venv", "node_modules", "cdk.out", "__pycache__", "tests",
        "data", "out"}


# [snip:runbook]
def check_runbook(text: str) -> list:
    heads = {h.strip().lower() for h in re.findall(r"^## (.+)$", text, re.M)}
    missing = [s for s in RUNBOOK_SECTIONS if s.lower() not in heads]
    problems = [f"missing section: {s}" for s in missing]
    body = text.split("\n", 1)[1] if "\n" in text else text
    if re.search(r"<[^>\n]+>", body):
        problems.append("placeholders in angle brackets are still there")
    if re.search(r"fill (them )?in|go here|\bTODO\b|\bTBD\b", body, re.I):
        problems.append("text still asks someone to fill something in")
    return problems
# [/snip]


# [snip:secrets]
def scan_secrets(root: Path) -> list:
    hits = []
    for path in root.rglob("*"):
        if (not path.is_file() or SKIP & set(path.relative_to(root).parts)
                or path.suffix in (".png", ".pdf", ".zip", ".gz", ".pyc")):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for m in SECRET.finditer(text):
            if not any(f in m.group(0) for f in FAKE):
                hits.append(str(path.relative_to(root)))
    return hits
# [/snip]


def check_project(root, scope_path=None, runbook_path=None) -> list:
    root = Path(root)
    results = []

    def add(name, ok, detail=""):
        results.append((name, bool(ok), detail))

    # [snip:project]
    scope_file = Path(scope_path or root / "docs" / "scope_example.yaml")
    if scope_file.exists():
        verdict = check_scope(load_scope(scope_file))
        add("Scoping sheet filled in", not verdict["errors"], "; ".join(verdict["errors"][:2]))
    else:
        add("Scoping sheet filled in", False, f"{scope_file.name} not found")

    wf = root / ".github" / "workflows" / "ci.yml"
    problems = check_workflow(wf.read_text(encoding="utf-8")) if wf.exists() else ["no ci.yml"]
    add("Pipeline signs in without stored keys and needs approval", not problems,
        "; ".join(problems[:2]))
    # [/snip]

    add("Tests exist", len(list((root / "tests").glob("test_*.py"))) >= 5 if
        (root / "tests").exists() else False, "tests/ folder")
    add("Evaluation baseline committed", (root / "data" / "eval" / "baseline_v2.json").exists()
        or any((root / "data" / "eval").glob("baseline_*.json")), "data/eval/baseline_*.json")
    add("Guardrail described and valid", not validate_spec(SPEC), "src/aie/guardrail_spec.py")

    env = root / ".env.example"
    add("Spending limits in the settings", env.exists() and "MAX_MODEL_CALLS" in
        env.read_text(encoding="utf-8"), ".env.example has MAX_MODEL_CALLS")

    rb = Path(runbook_path or root / "docs" / "runbook_cve_triage.md")
    rb_problems = check_runbook(rb.read_text(encoding="utf-8")) if rb.exists() else ["no runbook"]
    add("Runbook has every section", not rb_problems, "; ".join(rb_problems[:2]))

    gi = root / ".gitignore"
    add(".env is git-ignored", gi.exists() and re.search(r"^\.env$", gi.read_text(), re.M),
        ".gitignore")
    leaked = scan_secrets(root)
    add("No access keys in the files", not leaked, ", ".join(leaked[:3]))
    add("Logs and metrics code present", (root / "src" / "aie" / "obs.py").exists(),
        "src/aie/obs.py")
    return results
