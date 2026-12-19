"""Loaders for the public cyber data pack. Plain dicts in, plain dicts out."""
import csv
import gzip
import json
import re
from functools import lru_cache
from pathlib import Path

import yaml

from . import config

RAW = config.DATA_DIR / "raw"
SAMPLE = config.DATA_DIR / "sample"
CWE = re.compile(r"CWE-\d+", re.I)


def data_dir(use: str = "auto") -> Path:
    """'raw' = real downloads, 'sample' = synthetic test data, 'auto' = raw if present."""
    if use == "sample":
        return SAMPLE
    if use == "raw":
        return RAW
    return RAW if (RAW / "kev.json").exists() else SAMPLE


def load_kev(path) -> dict:
    """Return {cve_id: entry} from the KEV JSON file."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {v["cveID"]: v for v in data.get("vulnerabilities", [])}


def load_epss(path) -> dict:
    """Return {cve_id: (epss, percentile)}. Skips '#' comment lines at the top."""
    path = Path(path)
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as fh:
        rows = (line for line in fh if not line.startswith("#"))
        return {
            r["cve"]: (float(r["epss"]), float(r["percentile"]))
            for r in csv.DictReader(rows)
        }


def _cwes(container: dict) -> list:
    found = []
    for pt in container.get("problemTypes", []):
        for d in pt.get("descriptions", []):
            text = d.get("cweId") or d.get("description", "")
            found += [m.upper() for m in CWE.findall(text)]
    return sorted(set(found))


def _best_score(containers: list):
    """First CVSS score found, preferring newer versions. Returns dict or None."""
    for version in ("cvssV4_0", "cvssV3_1", "cvssV3_0", "cvssV2_0"):
        for c in containers:
            for m in c.get("metrics", []):
                if version in m and "baseScore" in m[version]:
                    s = m[version]
                    return {
                        "version": version,
                        "score": s["baseScore"],
                        "severity": s.get("baseSeverity"),
                        "vector": s.get("vectorString"),
                    }
    return None


def load_cve_record(path) -> dict:
    """Summarise one CVE JSON 5 record into a flat dict."""
    rec = json.loads(Path(path).read_text(encoding="utf-8"))
    meta = rec.get("cveMetadata", {})
    cna = rec.get("containers", {}).get("cna", {})
    adp = rec.get("containers", {}).get("adp", [])
    desc = next(
        (d["value"] for d in cna.get("descriptions", []) if d.get("lang", "").startswith("en")),
        "",
    )
    products = sorted(
        {f"{a.get('vendor', '?')} {a.get('product', '?')}" for a in cna.get("affected", [])}
    )
    cwes = set(_cwes(cna))
    for c in adp:
        cwes |= set(_cwes(c))
    return {
        "id": meta.get("cveId"),
        "state": meta.get("state"),
        "published": meta.get("datePublished"),
        "description": desc,
        "products": products,
        "cwes": sorted(cwes),
        "cvss": _best_score([cna] + adp),
        "references": [r["url"] for r in cna.get("references", [])][:10],
    }


def load_attack(path) -> list:
    """Return ATT&CK techniques (not revoked or deprecated) as flat dicts."""
    bundle = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for o in bundle.get("objects", []):
        if o.get("type") != "attack-pattern":
            continue
        if o.get("revoked") or o.get("x_mitre_deprecated"):
            continue
        refs = o.get("external_references", [])
        ref = next((r for r in refs if r.get("source_name") == "mitre-attack"), {})
        out.append(
            {
                "id": ref.get("external_id"),
                "name": o.get("name"),
                "description": o.get("description", ""),
                "tactics": [p["phase_name"] for p in o.get("kill_chain_phases", [])],
                "platforms": o.get("x_mitre_platforms", []),
                "is_subtechnique": bool(o.get("x_mitre_is_subtechnique")),
                "url": ref.get("url"),
            }
        )
    return out


def load_sigma(folder) -> list:
    """Return Sigma rules as flat dicts. Keeps 'author' because the licence requires credit."""
    rules = []
    for p in sorted(Path(folder).rglob("*.yml")):
        for doc in yaml.safe_load_all(p.read_text(encoding="utf-8")):
            if not isinstance(doc, dict) or "title" not in doc:
                continue
            tags = doc.get("tags") or []
            rules.append(
                {
                    "title": doc["title"],
                    "id": doc.get("id"),
                    "status": doc.get("status"),
                    "level": doc.get("level"),
                    "author": doc.get("author"),
                    "description": doc.get("description", ""),
                    "logsource": doc.get("logsource", {}),
                    "techniques": sorted(
                        t.split(".", 1)[1].upper() for t in tags if t.startswith("attack.t")
                    ),
                    "path": str(p),
                }
            )
    return rules


@lru_cache(maxsize=4)
def _kev(path):
    return load_kev(path)


@lru_cache(maxsize=4)
def _epss(path):
    return load_epss(path)


# [snip:dossier]
def dossier(cve_id: str, use: str = "auto") -> dict:
    """Everything the data pack knows about one CVE, in one dict."""
    cve_id = cve_id.strip().upper()
    base = data_dir(use)
    kev = _kev(str(base / "kev.json")).get(cve_id)
    epss = _epss(str(base / "epss.csv.gz")).get(cve_id)
    rec_path = base / "cve" / f"{cve_id}.json"
    return {
        "cve_id": cve_id,
        "data_source": base.name,
        "in_kev": kev is not None,
        "kev": kev,
        "epss": None if epss is None else {"score": epss[0], "percentile": epss[1]},
        "record": load_cve_record(rec_path) if rec_path.exists() else None,
# [/snip]
    }
