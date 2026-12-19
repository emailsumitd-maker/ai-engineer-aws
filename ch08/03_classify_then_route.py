"""Label the data, then route it. Shows the pattern labeller and its blind spot. Offline."""
import textwrap

from aie.providers import DEFAULT_POLICY
from aie.sensitivity import level_of

texts = [
    "Explain how CVE-2099-0001 is scored.",
    "Ticket from jane.doe@example.com about web01.corp being slow.",
    "Config: password = hunter2 and host 10.20.30.40",
    "Acme's board has not been told about last week's breach of the payroll system.",
]
for t in texts:
    level, why = level_of(t)
    route = DEFAULT_POLICY.pick(level)
    print(textwrap.shorten(t, 58, placeholder="..."))
    print(f"    labelled {level:<12} reasons {why or '-'}  -> {route.spec}")
