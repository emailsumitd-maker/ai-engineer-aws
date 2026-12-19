"""Turn a vulnerability description into a validated TriageNote."""
import sys

from aie import llm
from aie.data import dossier
from aie.guard import BUDGET
from aie.schemas import TriageNote
from aie.structured import extract

cve = sys.argv[1] if len(sys.argv) > 1 else "CVE-2099-0001"
record = dossier(cve)["record"]
if record is None:
    sys.exit(f"No CVE record for {cve}. Fetch it with: "
             f"uv run python scripts/fetch_data.py --cve {cve}")

note = extract(
    f"{record['id']}: {record['description']}",
    TriageNote,
    instruction=(
        "Extract the fields from this vulnerability description. "
        "Use 'unknown' when the text does not say."
    ),
)
print(note.model_dump_json(indent=2))
print(BUDGET.summary())
