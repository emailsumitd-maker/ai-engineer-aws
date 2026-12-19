"""Try the REAL guardrail on three kinds of text. Needs the deployed guardrail.

    $env:GUARDRAIL_ID = "<GuardrailId output>"
    $env:GUARDRAIL_VERSION = "<GuardrailVersion output>"
    uv run python ch37/03_apply_live.py --limit 20
Texts: (1) the 18 attack notes of Chapter 32, (2) 19 normal knowledge notes, (3) the 240
synthetic vulnerability descriptions. For each group it prints how many texts the guardrail
changed. Attacks SHOULD be caught; normal texts should NOT be touched. The second number is the
price of a strict setting: security text talks about attacks all day.
Cost: ApplyGuardrail is billed per text unit and per policy used (see the Bedrock pricing page).
--limit caps each group, so a first run is a few dozen calls.
"""
import os
import sys

import yaml

from aie import config
from aie.corpus import load_notes
from aie.evalfiles import load_eval_cases
from aie.guard_layer import BedrockGuard

limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
guard = BedrockGuard(os.environ["GUARDRAIL_ID"], os.environ.get("GUARDRAIL_VERSION", "DRAFT"),
                     region=config.AWS_REGION)

attacks = [c["text"] for c in yaml.safe_load(
    (config.DATA_DIR / "eval" / "injection_cases.yaml").read_text(encoding="utf-8"))]
notes = [n["text"] for n in load_notes() if n["id"] != "SYN-020"]
descriptions = [c["text"] for c in load_eval_cases()]
groups = {"attack notes": attacks, "normal notes": notes,
          "vulnerability descriptions": descriptions}

for name, texts in groups.items():
    texts = texts[:limit] if limit else texts
    changed = [t for t in texts if guard.apply("INPUT", t)["action"] == "GUARDRAIL_INTERVENED"]
    print(f"{name:<28} changed {len(changed):>3} of {len(texts):>3}")
    for text in changed[:2]:
        print(f"    e.g. {text[:90]}")
