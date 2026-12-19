"""Back-of-envelope maths for parallel model calls: how long, and will the quota hold?"""
from math import ceil


# [snip:math]
def wall_clock_seconds(items, seconds_per_call, concurrency):
    """Items are processed in 'waves' of `concurrency` calls; each wave takes one call's time."""
    return ceil(items / concurrency) * seconds_per_call


def peak_requests_per_minute(seconds_per_call, concurrency):
    """If `concurrency` calls are always in flight, this is how many start each minute."""
    return concurrency * 60 / seconds_per_call


def safe_concurrency(rpm_quota, seconds_per_call, headroom=0.7):
    """Largest concurrency that stays under `headroom` of the per-minute request quota."""
    return max(1, int(rpm_quota * headroom * seconds_per_call / 60))
# [/snip]
