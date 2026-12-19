"""Run the data-lake ingest three times against sample files. Runs offline.

A fake `fetch` returns the sample feeds that ship with the course. Run 1 stores them, run 2
finds nothing new, run 3 simulates a broken download (an HTML error page) that must not be
stored.
"""
import shutil
from datetime import date

from aie import config
from aie.ingest import FEEDS, DirStore, ingest

LAKE = config.OUT_DIR / "ch21_lake"
shutil.rmtree(LAKE, ignore_errors=True)
SAMPLE = {"kev": "kev.json", "epss": "epss.csv.gz", "attack": "attack.json"}


def fake_fetch(url: str) -> bytes:
    feed = next(f for f in FEEDS if url.startswith(f.url.split("{")[0]))
    return (config.DATA_DIR / "sample" / SAMPLE[feed.name]).read_bytes()


def broken_fetch(url: str) -> bytes:
    return b"<html><body>429 Too Many Requests</body></html>"


def show(title: str, report: list) -> None:
    print(title)
    for r in report:
        print(f"  {r['feed']:<7} {r['status']:<10} {r.get('key', r['detail'])}")


# [snip:run]
store = DirStore(LAKE)

show("run 1 (first day)", ingest(FEEDS, fake_fetch, store, date(2099, 3, 1)))
show("run 2 (next day, nothing changed)", ingest(FEEDS, fake_fetch, store, date(2099, 3, 2)))
show("run 3 (broken download)", ingest(FEEDS[:1], broken_fetch, store, date(2099, 3, 3)))
# [/snip]
print("\nfiles in the lake:")
for path in sorted(LAKE.rglob("*")):
    if path.is_file() and not path.name.endswith(".meta.json"):
        print(" ", path.relative_to(LAKE).as_posix())
