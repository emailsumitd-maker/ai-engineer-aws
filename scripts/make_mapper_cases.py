"""Build REAL labelled cases for the ATT&CK mapper from the ATT&CK data itself.

    uv run python scripts/fetch_data.py                     # downloads data/raw/attack.json
    uv run python scripts/make_mapper_cases.py              # writes data/eval/mapper_real.jsonl
    uv run python scripts/make_mapper_cases.py PATH.json 200   # another file, and a case limit

ATT&CK records, for many techniques, a sentence about HOW a named group, malware or tool used
it (a "relationship" object whose type is "uses"). Each such sentence plus its technique is a
labelled case written by MITRE analysts from public reports. Licence: MITRE ATT&CK terms of use
(keep the copyright notice): https://attack.mitre.org/resources/terms-of-use/
Caveat: many of these sentences NAME the technique, so they are easier than real reports.
"""

import json
import random
import sys
from pathlib import Path

from aie import config
from aie.mapper import clean_text

SOURCES = ("intrusion-set--", "malware--", "tool--", "campaign--")


def build_cases(bundle: dict, limit: int = 200, seed: int = 7) -> list:
    objects = bundle.get("objects", [])
    active = {}
    for o in objects:
        if o.get("type") != "attack-pattern" or o.get("revoked") or o.get("x_mitre_deprecated"):
            continue
        ref = next(
            (
                r
                for r in o.get("external_references", [])
                if r.get("source_name") == "mitre-attack"
            ),
            {},
        )
        if ref.get("external_id"):
            active[o["id"]] = ref["external_id"]
    # [snip:build]
    cases, seen = [], set()
    for o in objects:
        if o.get("type") != "relationship" or o.get("relationship_type") != "uses":
            continue
        if o.get("revoked") or o.get("x_mitre_deprecated"):
            continue
        if (
            not str(o.get("source_ref", "")).startswith(SOURCES)
            or o.get("target_ref") not in active
        ):
            continue
        text = clean_text(o.get("description", ""))
        if not 40 <= len(text) <= 400 or text in seen:
            continue
        seen.add(text)
        cases.append({"text": text, "gold": [active[o["target_ref"]]], "synthetic": False})
    # [/snip]
    random.Random(seed).shuffle(cases)
    cases = cases[:limit]
    for i, c in enumerate(cases, start=1):
        c["id"] = f"REAL-{i:04d}"
    return cases


if __name__ == "__main__":
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else config.DATA_DIR / "raw" / "attack.json"
    limit = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    if not src.exists():
        sys.exit(f"{src} not found. Run: uv run python scripts/fetch_data.py")
    cases = build_cases(json.loads(src.read_text(encoding="utf-8")), limit)
    out = config.DATA_DIR / "eval" / "mapper_real.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(json.dumps(c) for c in cases) + "\n", encoding="utf-8")
    print(f"wrote {out}: {len(cases)} cases from {src.name}")
