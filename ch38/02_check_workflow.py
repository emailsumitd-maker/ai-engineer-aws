"""Check .github/workflows/ci.yml, then break it four ways to see each mistake caught. Runs offline."""
from pathlib import Path

from aie.workflow_check import check_workflow

text = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
print("the course workflow:", check_workflow(text) or "no problems")

breaks = {
    "keys stored as secrets": text + "\n# AWS_ACCESS_KEY_ID: ${{ secrets.KEY }}\n",
    "deploy without an approval gate": text.replace("    environment: production\n", ""),
    "deploy from any branch": text.replace("    if: github.ref == 'refs/heads/main'\n"
                                           "    needs: [test, gate, live-eval]",
                                           "    needs: [test, gate, live-eval]"),
    "a stranger's action by tag": text.replace(
        "      - uses: actions/upload-artifact@v4",
        "      - uses: some-user/cool-action@v1\n      - uses: actions/upload-artifact@v4"),
}
for label, broken in breaks.items():
    print(f"\n{label}:")
    for problem in check_workflow(broken):
        print("   ", problem)
