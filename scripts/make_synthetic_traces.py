"""Write 300 SYNTHETIC agent runs as span files, for practising the report. Not real data.

The numbers come from a seeded random generator (log-normal latencies, occasional timeouts), so
the file is the same every time. It uses the real Tracer with a fake clock, so the shape of each
span is exactly what your own runs will produce.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from aie.obs import Tracer  # noqa: E402

rng = random.Random(2026)
now = [1_800_000_000.0]
tracer = Tracer(clock=lambda: now[0], new_id=lambda: f"{rng.getrandbits(64):016x}")


def spend(ms: float) -> None:
    now[0] += ms / 1000


def lognormal(median_ms: float, spread: float = 0.45) -> float:
    return median_ms * math.exp(rng.gauss(0, spread))


for i in range(300):
    cve = f"CVE-2099-{rng.randint(1, 60):04d}"
    try:
        with tracer.span("run", cve_id=cve):
            for step in range(rng.choice([1, 2, 2, 3])):
                with tracer.span("model_call", **{
                        "gen_ai.request.model": "synthetic-model",
                        "gen_ai.usage.input_tokens": rng.randint(900, 3200),
                        "gen_ai.usage.output_tokens": rng.randint(80, 420)}):
                    spend(lognormal(1800))
                    if rng.random() < 0.02:
                        spend(25000)
                        raise TimeoutError("model did not answer")
                with tracer.span("tool_call", tool=rng.choice(["kev_lookup", "epss_lookup",
                                                               "search_notes"])):
                    spend(lognormal(120))
            if rng.random() < 0.3:
                with tracer.span("approval_wait"):
                    spend(lognormal(40000, 0.8))
    except TimeoutError:
        pass
    spend(rng.uniform(200, 5000))

out = Path("out") / "synthetic_spans.jsonl"
out.parent.mkdir(exist_ok=True)
tracer.dump(out)
print(f"wrote {len(tracer.spans)} spans for 300 runs to {out}")
