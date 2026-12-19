"""Write a small SYNTHETIC copy of every data format into data/sample/. Nothing here is real."""
import gzip
import json

from aie import config

OUT = config.DATA_DIR / "sample"
(OUT / "cve").mkdir(parents=True, exist_ok=True)
(OUT / "sigma").mkdir(parents=True, exist_ok=True)

NOTE = "SYNTHETIC SAMPLE DATA for tests. Not a real vulnerability."

kev = {
    "title": "SYNTHETIC KEV sample",
    "catalogVersion": "0.0",
    "count": 2,
    "vulnerabilities": [
        {
            "cveID": "CVE-2099-0001",
            "vendorProject": "ExampleCorp",
            "product": "WebGateway",
            "vulnerabilityName": "ExampleCorp WebGateway Remote Code Execution",
            "dateAdded": "2099-01-05",
            "shortDescription": NOTE,
            "requiredAction": "Apply updates per vendor instructions.",
            "dueDate": "2099-01-26",
            "knownRansomwareCampaignUse": "Known",
            "notes": "",
            "cwes": ["CWE-94"],
        },
        {
            "cveID": "CVE-2099-0002",
            "vendorProject": "ExampleCorp",
            "product": "FileShare",
            "vulnerabilityName": "ExampleCorp FileShare Path Traversal",
            "dateAdded": "2099-02-10",
            "shortDescription": NOTE,
            "requiredAction": "Apply updates per vendor instructions.",
            "dueDate": "2099-03-03",
            "knownRansomwareCampaignUse": "Unknown",
            "notes": "",
            "cwes": ["CWE-22"],
        },
    ],
}
(OUT / "kev.json").write_text(json.dumps(kev, indent=2), encoding="utf-8")

epss_rows = [
    ("CVE-2099-0001", 0.9712, 0.9991),
    ("CVE-2099-0002", 0.4120, 0.9712),
    ("CVE-2099-0003", 0.0310, 0.6120),
    ("CVE-2099-0004", 0.0004, 0.0711),
]
with gzip.open(OUT / "epss.csv.gz", "wt", encoding="utf-8") as fh:
    fh.write("#model_version:synthetic,score_date:2099-01-01T00:00:00+0000\n")
    fh.write("cve,epss,percentile\n")
    for cve, score, pct in epss_rows:
        fh.write(f"{cve},{score},{pct}\n")


def record(cve, product, text, cwe, score):
    return {
        "dataType": "CVE_RECORD",
        "dataVersion": "5.1",
        "cveMetadata": {
            "cveId": cve,
            "state": "PUBLISHED",
            "datePublished": "2099-01-01T00:00:00Z",
        },
        "containers": {
            "cna": {
                "descriptions": [{"lang": "en", "value": f"{text} ({NOTE})"}],
                "affected": [{"vendor": "ExampleCorp", "product": product}],
                "problemTypes": [{"descriptions": [{"lang": "en", "cweId": cwe}]}],
                "metrics": [
                    {"cvssV3_1": {"baseScore": score, "baseSeverity": "CRITICAL",
                                  "vectorString": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"}}
                ],
                "references": [{"url": "https://example.invalid/advisory/" + cve}],
            }
        },
    }


recs = [
    record("CVE-2099-0001", "WebGateway", "Unauthenticated code injection in the admin API.",
           "CWE-94", 9.8),
    record("CVE-2099-0003", "MailRelay", "Header parsing flaw allows denial of service.",
           "CWE-400", 7.5),
]
for r in recs:
    cve = r["cveMetadata"]["cveId"]
    (OUT / "cve" / f"{cve}.json").write_text(json.dumps(r, indent=2), encoding="utf-8")


def tech(tid, name, tactic, text, sub=False):
    return {
        "type": "attack-pattern",
        "name": name,
        "description": f"{text} ({NOTE})",
        "kill_chain_phases": [{"kill_chain_name": "mitre-attack", "phase_name": tactic}],
        "x_mitre_platforms": ["Windows", "Linux"],
        "x_mitre_is_subtechnique": sub,
        "external_references": [
            {"source_name": "mitre-attack", "external_id": tid,
             "url": "https://attack.mitre.org/techniques/" + tid.replace(".", "/")}
        ],
    }


bundle = {
    "type": "bundle",
    "objects": [
        tech("T1190", "Exploit Public-Facing Application", "initial-access",
             "Adversaries exploit a weakness in an internet-facing service."),
        tech("T1059", "Command and Scripting Interpreter", "execution",
             "Adversaries abuse interpreters to run commands."),
        tech("T1059.001", "PowerShell", "execution",
             "Adversaries abuse PowerShell to run commands.", sub=True),
        {**tech("T1000", "Old Removed Technique", "execution", "Revoked."), "revoked": True},
        {"type": "intrusion-set", "name": "Not a technique"},
    ],
}
(OUT / "attack.json").write_text(json.dumps(bundle, indent=2), encoding="utf-8")

rule = """title: Synthetic PowerShell Encoded Command
id: 00000000-0000-4000-8000-000000000001
status: experimental
description: SYNTHETIC rule written for this course, not from SigmaHQ.
author: Course sample
level: medium
tags:
  - attack.execution
  - attack.t1059.001
logsource:
  category: process_creation
  product: windows
detection:
  selection:
    CommandLine|contains: ' -enc '
  condition: selection
"""
(OUT / "sigma" / "synthetic_powershell.yml").write_text(rule, encoding="utf-8")
print("wrote synthetic sample to", OUT.relative_to(config.ROOT))
for p in sorted(OUT.rglob("*")):
    if p.is_file():
        print(f"  {p.relative_to(OUT)}  {p.stat().st_size} bytes")
