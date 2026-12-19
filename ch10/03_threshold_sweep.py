"""Moving a confidence threshold: what you catch, what you miss, what you redact for nothing.

The detections are INVENTED for this demo (a score and whether it really was personal data).
A real service returns scores in the same shape; you would label real examples yourself.
"""
detections = [  # (score, really personal data?)
    (0.99, True), (0.98, True), (0.97, True), (0.95, True), (0.93, True), (0.91, True),
    (0.88, True), (0.86, False), (0.84, True), (0.80, True), (0.77, False), (0.74, True),
    (0.70, False), (0.66, True), (0.61, False), (0.58, False), (0.55, True), (0.52, False),
    (0.47, False), (0.41, False),
]
real = sum(1 for _, is_pii in detections if is_pii)
print(f"{len(detections)} detections, {real} are really personal data\n")
print(f"{'threshold':>9} {'redacted':>9} {'caught':>7} {'missed':>7} {'needlessly':>11}")
for t in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
    redacted = [is_pii for score, is_pii in detections if score >= t]
    caught = sum(redacted)
    print(f"{t:>9.2f} {len(redacted):>9} {caught:>7} {real - caught:>7} {len(redacted) - caught:>11}")

band = [d for d in detections if 0.5 <= d[0] < 0.9]
print(f"\nreview band 0.50 to 0.90 sends {len(band)} of {len(detections)} to a person, "
      f"{sum(1 for _, p in band if p)} of them really personal")
