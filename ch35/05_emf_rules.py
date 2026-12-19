"""Metric lines CloudWatch would silently ignore: our helper refuses them instead. Offline."""
from aie.obs import emf

# [snip:bad]
BAD = {
    "no metrics at all": dict(dimensions={"Service": "api"}, metrics={}),
    "dimension value is a number": dict(dimensions={"Service": 3}, metrics={"Runs": 1}),
    "dimension value is empty": dict(dimensions={"Service": ""}, metrics={"Runs": 1}),
    "metric value is text": dict(dimensions={"Service": "api"}, metrics={"Runs": "5"}),
    "metric value is a bool": dict(dimensions={"Service": "api"}, metrics={"Runs": True}),
    "unknown unit": dict(dimensions={"Service": "api"}, metrics={"Runs": 1},
                         units={"Runs": "Widgets"}),
}
for label, kwargs in BAD.items():
    try:
        emf("AIE/Agent", **kwargs)
        print(f"{label:<30} accepted")
    except ValueError as exc:
        print(f"{label:<30} refused: {str(exc)[:46]}")
# [/snip]

good = emf("AIE/Agent", {"Service": "api"}, {"Runs": 1}, {"Runs": "Count"}, clock=lambda: 1.0)
import json

line = json.loads(good)
directive = line["_aws"]["CloudWatchMetrics"][0]
print("\na good line, part by part:")
print("  Timestamp :", line["_aws"]["Timestamp"])
print("  Namespace :", directive["Namespace"])
print("  Dimensions:", directive["Dimensions"])
print("  Metrics   :", directive["Metrics"])
print("  top level :", {k: v for k, v in line.items() if k != "_aws"})
