"""Checks and statistics for evaluating agents. Plain Python: no model needed."""
import math


# [snip:traj]
def tool_names(messages: list) -> list:
    """Names of tools the agent asked for, in order."""
    return [c["name"] for m in messages if getattr(m, "type", "") == "ai"
            for c in (getattr(m, "tool_calls", None) or [])]


def model_steps(messages: list) -> int:
    return sum(1 for m in messages if getattr(m, "type", "") == "ai")


def check_trajectory(messages: list, *, required=(), forbidden=(), max_calls: int = 8) -> list:
    """Return a list of problems with the path the agent took (empty list = fine)."""
    names = tool_names(messages)
    problems = [f"never called {t}" for t in required if t not in names]
    problems += [f"called forbidden tool {t}" for t in forbidden if t in names]
    if len(names) > max_calls:
        problems.append(f"{len(names)} tool calls (limit {max_calls})")
    repeats = {n for n in names if names.count(n) > 2}
    problems += [f"called {n} more than twice" for n in sorted(repeats)]
    return problems
# [/snip]


# [snip:wilson]
def wilson(passes: int, n: int, z: float = 1.96) -> tuple:
    """95% confidence interval for a pass rate (Wilson score). Honest about small samples."""
    if n == 0:
        return 0.0, 1.0
    p = passes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)
# [/snip]


def pass_rate(results: list) -> dict:
    n, passes = len(results), sum(bool(r) for r in results)
    low, high = wilson(passes, n)
    return {"n": n, "passes": passes, "rate": passes / n if n else 0.0, "low": low, "high": high}


def describe(rate: dict) -> str:
    return (f"{rate['passes']}/{rate['n']} = {rate['rate']:.0%} "
            f"(95% interval {rate['low']:.0%} to {rate['high']:.0%})")
