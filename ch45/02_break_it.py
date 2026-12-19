"""Break the system on purpose and see which acceptance check notices. Runs offline.

    uv run python ch45/02_break_it.py

A test suite that never fails proves nothing. Each line below damages ONE thing, runs the same
checks as 01_acceptance.py, and prints which checks went red. A damage that no check notices is a
hole in the suite.
"""

import sys
import tempfile
from functools import partial
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from asgi_client import call, run  # noqa: E402

from aie import api_prod, approval_graph, capstone  # noqa: E402

DAMAGE = [
    (
        "guard fails OPEN when the service is down",
        mock.patch.object(
            capstone, "GuardedService", partial(capstone.GuardedService, on_error="allow")
        ),
    ),
    (
        "duplicate tickets (the 'already exists' lookup removed)",
        mock.patch.object(approval_graph, "find_ticket", lambda cve_id, path: None),
    ),
    (
        "audit verification always says OK",
        mock.patch.object(capstone, "verify", lambda path: (True, 3)),
    ),
    (
        "approver group renamed, so nobody can approve",
        mock.patch.object(api_prod, "APPROVER_GROUP", "nobody"),
    ),
    (
        "the evaluation gate always passes",
        mock.patch.object(capstone, "gate", lambda a, b, **kw: {"passed": True, "p": 1.0}),
    ),
    ("malformed ids accepted", mock.patch("aie.runs.CVE_ID", mock.Mock(match=lambda text: True))),
]

for label, damage in DAMAGE:
    with damage, tempfile.TemporaryDirectory() as tmp:
        checks = capstone.run_acceptance(ROOT, tmp, call=call, run=run)
    red = [c.id for c in checks if not c.ok and c.id != "A13"]
    print(f"{label}\n    red: {', '.join(red) or 'NONE (a hole in the suite!)'}")
