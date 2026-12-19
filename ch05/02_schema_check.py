"""Check data files before loading them: one good file and four broken ones. Offline."""
import json
import tempfile
import textwrap
from pathlib import Path

from aie.dataschema import check_epss, check_kev

work = Path(tempfile.mkdtemp())
entry = {"cveID": "CVE-2099-0001", "dateAdded": "2099-01-05"}
files = {
    "kev good": (check_kev, json.dumps({"vulnerabilities": [entry]})),
    "kev renamed key": (check_kev, json.dumps({"vulnerabilities": [{"id": "CVE-2099-0001"}]})),
    "kev new layout": (check_kev, json.dumps({"items": [entry]})),
    "kev html page": (check_kev, "<html>404 Not Found</html>"),
    "epss good": (check_epss, "#model_version:v2099\ncve,epss,percentile\nCVE-2099-0001,0.97,0.99\n"),
    "epss percent not fraction": (check_epss, "cve,epss,percentile\nCVE-2099-0001,97.1,99.9\n"),
}
for name, (check, text) in files.items():
    path = work / (name.replace(" ", "_") + ".txt")
    path.write_text(text, encoding="utf-8")
    found = "; ".join(check(path)) or "looks right"
    print(f"{name:<26}", textwrap.shorten(found, 68, placeholder=" ..."))
