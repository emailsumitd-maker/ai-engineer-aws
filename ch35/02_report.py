"""Answer 'how are we doing?' from span files. Runs offline on SYNTHETIC data.

First:  uv run python scripts/make_synthetic_traces.py     (writes out/synthetic_spans.jsonl)
The prices are made-up round numbers so the arithmetic is easy to check; put your own
PRICE_IN_PER_1K and PRICE_OUT_PER_1K from the Bedrock pricing page in .env for real use.
"""
import json
import os

from aie import config
from aie.trace_report import load_spans, report, slowest

spans = load_spans(os.getenv("SPANS", "out/synthetic_spans.jsonl"))
price_in = config.PRICE_IN_PER_1K if config.PRICE_IN_PER_1K is not None else 0.001
price_out = config.PRICE_OUT_PER_1K if config.PRICE_OUT_PER_1K is not None else 0.005
print(json.dumps(report(spans, price_in, price_out), indent=2))
print("\nslowest runs (trace id, ms, CVE):")
for row in slowest(spans):
    print("  ", row)
