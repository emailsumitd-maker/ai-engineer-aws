"""What does one question cost on Athena? Hand arithmetic, runs offline.

Athena bills for the bytes it SCANS, not for the rows it returns (pricing page: $5 per TB, data
rounded up to the nearest megabyte, 10 MB minimum per query). These numbers are arithmetic from
those rules and from the size of our own CSV file: they are not measured on Athena.
"""
import csv

from aie import config

PRICE_PER_TB = 5.00
MIN_BYTES = 10 * 1_000_000          # 10 MB minimum per query
TB = 1_000_000_000_000


# [snip:cost]
def query_cost(bytes_scanned: float) -> float:
    return max(bytes_scanned, MIN_BYTES) / TB * PRICE_PER_TB
# [/snip]


path = config.DATA_DIR / "sample" / "findings.csv"
size = path.stat().st_size
with open(path, newline="", encoding="utf-8") as fh:
    rows = list(csv.reader(fh))
header, body = rows[0], rows[1:]
# [snip:share]
col_bytes = {h: sum(len(r[i]) + 1 for r in body) for i, h in enumerate(header)}
share = {h: b / sum(col_bytes.values()) for h, b in col_bytes.items()}
# [/snip]

print(f"our file: {size:,} bytes, {len(body):,} rows")
print(f"billed as {max(size, MIN_BYTES):,} bytes (10 MB minimum): "
      f"${query_cost(size):.5f} a query")
print(f"10,000 questions a month: ${10_000 * query_cost(size):.2f}\n")

two = share["severity"] + share["status"]
print(f"a question that needs only severity and status touches {two:.0%} of the bytes")
print("(a columnar format reads only those columns; a CSV reads every column)\n")

print(f"{'table size (CSV)':<18} {'CSV, all':>10} {'Parquet,2':>10} {'+ 1 of 12 months':>18}")
SCALES = [("130 KB (ours)", 1), ("130 MB", 1_000), ("13 GB", 100_000), ("1.3 TB", 10_000_000)]
for label, scale in SCALES:
    full = size * scale
    print(f"{label:<18} ${query_cost(full):>9.4f} ${query_cost(full * two):>9.4f} "
          f"${query_cost(full * two / 12):>17.5f}")
