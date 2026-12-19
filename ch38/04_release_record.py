"""Write and check a release record, then show what changes between two releases. Runs offline.

The git id and model names are DEMO values. In the pipeline they come from GITHUB_SHA and from
your repository variables, and the guardrail version from the stack output of Chapter 37.
"""
from aie import release
from aie.evalfiles import aligned, load_result
from aie.evalstats import gate

baseline = load_result("data/eval/baseline_v2.json")
candidate = load_result("out/candidate_v3.json")
a, b, _ = aligned(baseline, candidate)
verdict = gate(a, b)
demo_models = {"fast": "demo-fast-model-id", "smart": "demo-smart-model-id"}

first = release.build_manifest("1" * 40, demo_models, "1", candidate, verdict)
print("problems:", release.check_manifest(first) or "none")
release.save(first, "out/release.json")

second = release.build_manifest("2" * 40, {**demo_models, "smart": "demo-new-smart-model"},
                                "2", candidate, verdict)
print("\nwhat changed from release 1 to release 2:")
for key, (before, after) in release.diff(first, second).items():
    print(f"  {key}: {before} -> {after}")

print("\na draft guardrail is refused:")
draft = release.build_manifest("3" * 40, demo_models, "DRAFT", candidate, verdict)
print(" ", release.check_manifest(draft))
