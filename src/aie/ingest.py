"""Download public security feeds into a data lake, safely. Standard library only.

The same code runs on your laptop (DirStore), in a test (a fake fetch) and in Lambda
(S3Store). Rules it enforces:
* validate BEFORE storing: a bad download never replaces good data;
* date-partitioned keys (raw/<feed>/dt=YYYY-MM-DD/<file>): old copies are kept;
* skip a download whose content hash equals the latest stored copy;
* every object carries its source URL, licence, hash and fetch time;
* one feed failing does not stop the others.
"""
import gzip
import hashlib
import json
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable, Optional

MAX_BYTES = 150 * 1024 * 1024
USER_AGENT = "ai-engineer-course/1.0 (learning project)"


def _json_with(key: str, inner: Optional[str] = None) -> Callable[[bytes], str]:
    def check(data: bytes) -> str:
        obj = json.loads(data)
        items = obj.get(key) if isinstance(obj, dict) else None
        if not isinstance(items, list) or not items:
            raise ValueError(f"expected a JSON object with a non-empty list '{key}'")
        if inner and inner not in items[0]:
            raise ValueError(f"first item has no '{inner}'")
        return f"{len(items)} {key}"
    return check


def _epss_check(data: bytes) -> str:
    text = gzip.decompress(data).decode("utf-8", errors="replace")
    lines = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
    if not lines or not lines[0].lower().startswith("cve,epss"):
        raise ValueError("not an EPSS csv (header should start with cve,epss)")
    return f"{len(lines) - 1} scores"


@dataclass(frozen=True)
class Feed:
    name: str
    url: str              # may contain {day}
    filename: str
    licence: str
    validate: Callable[[bytes], str]


# [snip:feeds]
FEEDS = [
    Feed("kev",
         "https://raw.githubusercontent.com/cisagov/kev-data/develop/"
         "known_exploited_vulnerabilities.json",
         "kev.json", "CC0 (CISA kev-data). https://github.com/cisagov/kev-data",
         _json_with("vulnerabilities", "cveID")),
    Feed("epss", "https://epss.empiricalsecurity.com/epss_scores-{day}.csv.gz",
         "epss.csv.gz", "FIRST EPSS: free to use, cite FIRST. https://www.first.org/epss/",
         _epss_check),
    Feed("attack",
         "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/"
         "enterprise-attack/enterprise-attack.json",
         "attack.json",
         "MITRE ATT&CK terms of use: https://attack.mitre.org/resources/terms-of-use/",
         _json_with("objects")),
]
# [/snip]


class DirStore:
    """Stores objects as files; metadata goes in a .meta.json file beside each one."""

    def __init__(self, root):
        self.root = Path(root)

    def put(self, key: str, data: bytes, meta: dict) -> None:
        path = self.root / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        Path(str(path) + ".meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    def latest_sha(self, prefix: str) -> Optional[str]:
        files = sorted((self.root / prefix).glob("dt=*/*.meta.json"))
        return json.loads(files[-1].read_text(encoding="utf-8"))["sha256"] if files else None


class S3Store:
    """Same interface on Amazon S3."""

    def __init__(self, s3_client, bucket: str):
        self.s3, self.bucket = s3_client, bucket

    def put(self, key: str, data: bytes, meta: dict) -> None:
        self.s3.put_object(Bucket=self.bucket, Key=key, Body=data,
                           Metadata={k: str(v)[:1000] for k, v in meta.items()},
                           ServerSideEncryption="AES256")

    def latest_sha(self, prefix: str) -> Optional[str]:
        keys = []
        pages = self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.bucket,
                                                                  Prefix=prefix + "/")
        for page in pages:
            keys += [o["Key"] for o in page.get("Contents", [])]
        if not keys:
            return None
        head = self.s3.head_object(Bucket=self.bucket, Key=max(keys))
        return head["Metadata"].get("sha256")


def http_fetch(url: str) -> bytes:
    """Download with a timeout and a size cap. The only function here that uses the network."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:      # noqa: S310
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"download is larger than {MAX_BYTES} bytes")
    return data


# [snip:fetch]
def ingest(feeds, fetch: Callable[[str], bytes], store, today: date = None,
           now: datetime = None) -> list:
    today = today or date.today()
    now = now or datetime.now(timezone.utc)
    report = []
    for feed in feeds:
        url = feed.url.format(day=today.isoformat())
        row = {"feed": feed.name, "url": url, "status": "", "detail": ""}
        try:
            data = fetch(url)
            row["detail"] = feed.validate(data)
        except Exception as exc:                          # one bad feed must not stop the rest
            row["status"] = "failed" if not isinstance(exc, ValueError) else "invalid"
            row["detail"] = f"{type(exc).__name__}: {str(exc)[:150]}"
            report.append(row)
            continue
# [/snip]
        # [snip:store]
        sha = hashlib.sha256(data).hexdigest()
        if store.latest_sha(f"raw/{feed.name}") == sha:
            row["status"] = "unchanged"
        else:
            key = f"raw/{feed.name}/dt={today.isoformat()}/{feed.filename}"
            store.put(key, data, {"sha256": sha, "source_url": url, "licence": feed.licence,
                                  "fetched_at": now.isoformat(timespec="seconds"),
                                  "bytes": len(data)})
            row["status"], row["key"] = "stored", key
        report.append(row)
        # [/snip]
    return report
