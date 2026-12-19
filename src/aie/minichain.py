"""LangChain's core idea rebuilt in about 80 lines, so nothing in a chain is a mystery.

This is a teaching model, not LangChain. Real Runnables add typing, async, config
propagation and much more, but the mechanism below is the same one.
"""
from concurrent.futures import ThreadPoolExecutor


# [snip:runnable]
class Runnable:
    """Anything with invoke(). The rest is derived from it."""

    def invoke(self, x, callbacks=()):
        raise NotImplementedError

    def batch(self, xs, max_concurrency=4, callbacks=()):
        with ThreadPoolExecutor(max_workers=max_concurrency) as pool:
            return list(pool.map(lambda x: self.invoke(x, callbacks), xs))

    def stream(self, x, callbacks=()):
        yield self.invoke(x, callbacks)            # default: one big piece

    def __or__(self, other):                       # this is what the | symbol calls
        return Sequence([self, other])
# [/snip]


# [snip:sequence]
class Sequence(Runnable):
    """a | b | c: feed each output into the next piece."""

    def __init__(self, steps):
        self.steps = []
        for step in steps:                     # flatten: (a | b) | c is a | b | c
            self.steps += step.steps if isinstance(step, Sequence) else [step]

    def invoke(self, x, callbacks=()):
        for step in self.steps:
            for cb in callbacks:
                cb("start", step, x)
            x = step.invoke(x, callbacks)
            for cb in callbacks:
                cb("end", step, x)
        return x

    def stream(self, x, callbacks=()):
        for step in self.steps[:-1]:               # everything before the last step runs fully
            x = step.invoke(x, callbacks)
        yield from self.steps[-1].stream(x, callbacks)   # only the last step streams
# [/snip]


class Lambda(Runnable):
    def __init__(self, fn, name=None):
        self.fn, self.name = fn, name or getattr(fn, "__name__", "fn")

    def invoke(self, x, callbacks=()):
        return self.fn(x)


class Prompt(Runnable):
    def __init__(self, template):
        self.template = template

    def invoke(self, x, callbacks=()):
        return self.template.format(**x)


class FakeModel(Runnable):
    """Returns scripted replies, and can be told to fail the first n calls."""

    def __init__(self, replies, fail_first=0):
        self.replies, self.fail_first, self.calls = list(replies), fail_first, 0

    def invoke(self, x, callbacks=()):
        self.calls += 1
        if self.calls <= self.fail_first:
            raise TimeoutError("throttled")
        index = min(self.calls - self.fail_first - 1, len(self.replies) - 1)
        return self.replies[index]

    def stream(self, x, callbacks=()):
        yield from self.invoke(x, callbacks).split(" ")


class Parallel(Runnable):
    """{'a': chain1, 'b': chain2}: the same input to each, results in a dict."""

    def __init__(self, branches):
        self.branches = branches

    def invoke(self, x, callbacks=()):
        return {k: r.invoke(x, callbacks) for k, r in self.branches.items()}


# [snip:retry]
class Retry(Runnable):
    """What .with_retry() does: try again on listed errors, up to a limit."""

    def __init__(self, inner, attempts=3, errors=(TimeoutError,)):
        self.inner, self.attempts, self.errors = inner, attempts, errors

    def invoke(self, x, callbacks=()):
        for attempt in range(1, self.attempts + 1):
            try:
                return self.inner.invoke(x, callbacks)
            except self.errors:
                if attempt == self.attempts:
                    raise

# [/snip]


# [snip:fallback]
class Fallback(Runnable):
    """What .with_fallbacks() does: if the main one raises, try the next."""

    def __init__(self, main, backups):
        self.options = [main, *backups]

    def invoke(self, x, callbacks=()):
        last = None
        for option in self.options:
            try:
                return option.invoke(x, callbacks)
            except Exception as err:  # noqa: BLE001
                last = err
        raise last
# [/snip]
