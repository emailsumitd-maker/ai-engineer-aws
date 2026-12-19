"""How long does a batch take, and what concurrency fits your quota? Offline arithmetic."""
from aie.fanout_math import peak_requests_per_minute, safe_concurrency, wall_clock_seconds

# [snip:table]
ITEMS, SECONDS = 25, 3
print(f"{ITEMS} items, {SECONDS} s per call")
print("concurrency  wall clock  peak requests/min")
for c in (1, 5, 10, 25):
    print(f"{c:>11}  {wall_clock_seconds(ITEMS, SECONDS, c):>8} s  "
          f"{peak_requests_per_minute(SECONDS, c):>10.0f}")
print("quota of 100 requests/min, 70% headroom ->",
      "concurrency", safe_concurrency(100, SECONDS))
# [/snip]
