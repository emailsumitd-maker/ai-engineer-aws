"""LangChain's mechanism rebuilt in ~80 lines (src/aie/minichain.py). Offline, free."""
from aie.minichain import FakeModel, Fallback, Lambda, Prompt, Retry

# [snip:trace]
trace = []
log = lambda kind, step, x: trace.append(f"{kind:5} {type(step).__name__:9} {x!r}")  # noqa: E731
chain = Prompt("Summarise: {text}") | FakeModel(["Remote code execution."]) | Lambda(str.upper)
print(chain.invoke({"text": "admin API bug"}, callbacks=[log]))
print(*trace, sep="\n")
# [/snip]

# [snip:resilient]
flaky = FakeModel(["ok after retries"], fail_first=2)        # fails twice, then works
print(Retry(flaky, attempts=3).invoke("q"), "| model was called", flaky.calls, "times")

down = FakeModel(["never"], fail_first=99)
print(Fallback(Retry(down, attempts=2), [FakeModel(["backup answered"])]).invoke("q"),
      "| main model was called", down.calls, "times")
# [/snip]
