"""When does prompt caching pay? Example rates only: replace them with your model's."""
from aie.costlevers import break_even_calls, cache_saving

RATES = dict(rate_in=1.00e-6, rate_write=1.25e-6, rate_read=0.10e-6)  # money per token, made up

print("break-even after", break_even_calls(**RATES), "calls")
for calls in (1, 2, 10, 100):
    r = cache_saving(6000, calls, **RATES)
    print(f"{calls:>4} calls with a 6,000-token prefix: saving {r['saving_pct']:5.1f}%")
