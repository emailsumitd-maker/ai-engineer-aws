"""Run the whole offline acceptance suite of the CVE triage analyst. Runs offline.

    uv run python ch45/01_acceptance.py

No AWS, no model. A pass means the machinery you built over 35 chapters works together; it says
nothing about how good a real model is, and nothing about your deployed stacks.
A13 (project readiness) is a review for YOU: it lists what is still open in your own project and
does not make the run fail. The run exits 1 only if one of the other checks fails.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))  # the tiny ASGI client used by the tests

from asgi_client import call, run  # noqa: E402

from aie.capstone import run_acceptance, to_json  # noqa: E402

checks = run_acceptance(ROOT, ROOT / "out" / "ch45", call=call, run=run)
width = max(len(c.requirement) for c in checks)
for c in checks:
    mark = "PASS" if c.ok else ("OPEN" if c.id == "A13" else "FAIL")
    print(f"{c.id}  ch {c.chapter:<5}  {mark}  {c.requirement:<{width}}")
    print(f"      {c.detail}")

blocking = [c for c in checks if not c.ok and c.id != "A13"]
(ROOT / "out" / "ch45").mkdir(parents=True, exist_ok=True)
(ROOT / "out" / "ch45" / "acceptance.json").write_text(to_json(checks), encoding="utf-8")
print()
print(
    f"{sum(c.ok for c in checks)} of {len(checks)} pass; "
    f"{len(blocking)} blocking failure(s); report in out/ch45/acceptance.json"
)
sys.exit(1 if blocking else 0)
