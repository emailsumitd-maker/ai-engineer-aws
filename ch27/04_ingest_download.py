"""Download the real public feeds into a local folder lake. Needs internet.

Safe to run: it only downloads and writes under outputs/ch21_real_lake. To copy the result to
your S3 lake afterwards, see the aws s3 sync command in the chapter.
"""
from aie import config
from aie.ingest import FEEDS, DirStore, http_fetch, ingest

store = DirStore(config.OUT_DIR / "ch21_real_lake")
for row in ingest(FEEDS, http_fetch, store):
    print(f"{row['feed']:<7} {row['status']:<10} {row.get('key', row['detail'])}")
