"""What a hash chain detects, and what it cannot. Offline; writes to out/ch15/."""
import json
import tempfile
from pathlib import Path

from aie.audit import AuditLog, verify

work = Path(tempfile.mkdtemp())
path = work / "audit.jsonl"
tick = iter(range(1000, 2000))
log = AuditLog(path, clock=lambda: next(tick))
for who, what in [("agent", "lookup CVE-2099-0001"), ("agent", "propose ticket P1"),
                  ("alice", "approve ticket"), ("agent", "create ticket T-1")]:
    last = log.append({"who": who, "what": what})
print("four records written; the last fingerprint starts", last["hash"][:12])
print("intact log:            ", verify(path))

lines = path.read_text().splitlines()
edited = [json.loads(x) for x in lines]
edited[1]["what"] = "propose ticket P4"
path.write_text("\n".join(json.dumps(r) for r in edited) + "\n")
print("line 2 edited:         ", verify(path), "(first line that no longer fits the chain)")

path.write_text("\n".join(lines) + "\n")
path.write_text("\n".join(lines[:1] + lines[2:]) + "\n")
print("line 2 deleted:        ", verify(path))

path.write_text("\n".join(lines[:3]) + "\n")
print("last line cut off:     ", verify(path), "<- still 'intact'")
anchor = last["hash"]
final = json.loads(path.read_text().splitlines()[-1])["hash"]
print("saved last fingerprint matches the file?", final == anchor, "<- this is what catches it")
