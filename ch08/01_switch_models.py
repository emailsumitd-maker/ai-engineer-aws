"""Ask three models the same question through one interface. Needs Bedrock; Ollama is optional.

Usage: uv run python ch08/01_switch_models.py [ollama-tag]      e.g.  gpt-oss:20b
"""
import sys

from aie.guard import BUDGET
from aie.providers import build_model

QUESTION = "In one sentence: why can a CVSS 9.8 flaw be a lower priority than a CVSS 6.5 one?"

specs = ["bedrock:fast", "bedrock:smart"]
if len(sys.argv) > 1:
    specs.append(f"ollama:{sys.argv[1]}")  # a model you have already pulled with `ollama pull`

for spec in specs:
    try:
        # [snip:switch]
        reply = build_model(spec, temperature=0).invoke(QUESTION)
        print(f"{spec:<22} {reply.content.strip()[:150]}")
        # [/snip]
    except Exception as err:  # noqa: BLE001 - show the problem, keep going
        print(f"{spec:<22} FAILED: {type(err).__name__}: {str(err)[:100]}")
print(BUDGET.summary())
