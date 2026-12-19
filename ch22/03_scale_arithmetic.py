"""How big will the index be, and when does exact search stop being enough? Runs offline.

Pure arithmetic from the embedding size. Use it before you choose a store.
"""
BYTES_PER_FLOAT = 4          # float32, the only data type the S3 Vectors CLI lists


def index_megabytes(chunks: int, dims: int) -> float:
    return chunks * dims * BYTES_PER_FLOAT / 1_000_000


def brute_force_ms(chunks: int, dims: int, flops_per_second: float = 5e9) -> float:
    """One question needs chunks x dims multiply-adds; a laptop core does billions a second."""
    return chunks * dims * 2 / flops_per_second * 1000


print(f"{'chunks':>10} {'dims':>5} {'vectors MB':>11} {'exact search ms (estimate)':>28}")
for chunks in (1_000, 50_000, 1_000_000, 50_000_000):
    for dims in (256, 1024):
        print(f"{chunks:>10,} {dims:>5} {index_megabytes(chunks, dims):>11,.1f} "
              f"{brute_force_ms(chunks, dims):>28,.1f}")
print("\nThe estimate ignores memory speed and filters. It shows the order of magnitude only.")
