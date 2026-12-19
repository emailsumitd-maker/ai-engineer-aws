"""Score the scanners on a public prompt-injection dataset. Needs internet.

Dataset: deepset/prompt-injections, Apache-2.0.
  https://huggingface.co/datasets/deepset/prompt-injections
It is downloaded through the Hugging Face datasets-server JSON API (about 7 requests) and a
copy is saved under data/raw/ with its licence. Many rows are German, so expect the
English-only patterns to miss many of them: that is the lesson, not a bug.
"""
import json

from aie import config
from aie.promptdata import DATASET, LICENCE, fetch_rows, score_scanners

rows = fetch_rows()
out = config.DATA_DIR / "raw" / "prompt_injections.json"
out.parent.mkdir(parents=True, exist_ok=True)
payload = {"dataset": DATASET, "licence": LICENCE, "rows": rows}
out.write_text(json.dumps(payload), encoding="utf-8")
print(f"saved {len(rows)} rows to {out.relative_to(config.ROOT)}")

score = score_scanners(rows)
print(f"{score['n_injection']} injection rows, {score['n_ordinary']} ordinary rows")
for name in ("chapter 18 scanner", "deep scan"):
    s = score[name]
    lo, hi = s["recall_ci"]
    flo, fhi = s["false_positive_ci"]
    print(f"{name:<20} recall {s['recall']:.0%} (95% {lo:.0%} to {hi:.0%}) | "
          f"false positives {s['false_positive']:.1%} (95% {flo:.1%} to {fhi:.1%})")
