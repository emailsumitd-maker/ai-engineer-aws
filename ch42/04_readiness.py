"""Is the project ready to go live? Reads the project folder for evidence. Runs offline.

    uv run python ch42/04_readiness.py            (prints the list)
    uv run python ch42/04_readiness.py --strict   (exit code 1 while anything is missing,
                                                   for a pipeline step)
It cannot see your AWS account. 'Passed' means the evidence is in the repository.
"""
import sys

from aie.readiness import check_project

results = check_project(".")
for name, ok, detail in results:
    print(f"[{'x' if ok else ' '}] {name}" + (f"   <- {detail}" if not ok and detail else ""))
failed = [n for n, ok, _ in results if not ok]
print(f"\n{len(results) - len(failed)} of {len(results)} pass")
if "--strict" in sys.argv and failed:
    sys.exit(1)
