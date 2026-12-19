"""Run two agent runs and look at what the API would print. Runs offline.

Every line is JSON. Lines with an "_aws" member are metrics that CloudWatch extracts by itself
(Embedded Metric Format). To keep the screen readable, metric lines are shown in short form,
and the first one is then shown in full.
"""
import json
import tempfile
from pathlib import Path

from aie.obs import ObservedRunner
from aie.runs import OfflineRunner

lines = []
tickets = Path(tempfile.mkdtemp()) / "tickets.jsonl"
runner = ObservedRunner(OfflineRunner(tickets), emit=lines.append)
urgent = runner.start("CVE-2099-0001")          # waits for a person
runner.start("CVE-2099-0003")                   # finishes by itself
runner.resume(urgent, True, "dana")             # the person says yes

for line in lines:
    data = json.loads(line)
    if "_aws" in data:
        names = [m["Name"] for m in data["_aws"]["CloudWatchMetrics"][0]["Metrics"]]
        print("METRIC ", ", ".join(f"{n}={data[n]}" for n in names))
    else:
        data.pop("ts")                               # the time is noise on this page
        print("EVENT  ", json.dumps(data))

first = next(json.loads(x) for x in lines if "_aws" in x)
print("\nthe first metric line in full:")
print(json.dumps(first, indent=2))
