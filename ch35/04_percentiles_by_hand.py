"""Why averages mislead: 20 run times, worked by hand. Runs offline."""
from statistics import mean

from aie.trace_report import percentile

# [snip:data]
RUN_SECONDS = [4, 4, 5, 5, 5, 6, 6, 6, 7, 7, 7, 8, 8, 8, 9, 9, 10, 11, 48, 95]
# [/snip]

# [snip:stats]
print(f"runs        {len(RUN_SECONDS)}")
print(f"mean        {mean(RUN_SECONDS):.1f} s")
print(f"p50 (rank {10})  {percentile(RUN_SECONDS, 50)} s")
print(f"p95 (rank {19})  {percentile(RUN_SECONDS, 95)} s")
print(f"max         {max(RUN_SECONDS)} s")
# [/snip]

# [snip:alarm]
LIMIT = 15
print(f"\nalarm on mean > {LIMIT}s fires: {mean(RUN_SECONDS) > LIMIT}")
print(f"alarm on p95  > {LIMIT}s fires: {percentile(RUN_SECONDS, 95) > LIMIT}")
print(f"runs over {LIMIT}s: {sum(s > LIMIT for s in RUN_SECONDS)} of {len(RUN_SECONDS)}")
# [/snip]
