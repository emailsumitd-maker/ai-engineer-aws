from aie.fanout_math import peak_requests_per_minute, safe_concurrency, wall_clock_seconds


def test_sequential_and_parallel_time():
    assert wall_clock_seconds(25, 3, 1) == 75
    assert wall_clock_seconds(25, 3, 5) == 15
    assert wall_clock_seconds(26, 3, 5) == 18        # a last, partly empty wave still costs a wave


def test_peak_rate():
    assert peak_requests_per_minute(3, 5) == 100
    assert peak_requests_per_minute(6, 10) == 100


def test_safe_concurrency_stays_under_quota():
    c = safe_concurrency(rpm_quota=100, seconds_per_call=3)
    assert c == 3
    assert peak_requests_per_minute(3, c) <= 100 * 0.7 + 1e-9
    assert safe_concurrency(1, 1) == 1
