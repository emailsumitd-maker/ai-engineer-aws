"""Three production habits: rate limiting, timeouts, and total token usage."""
from langchain_core.callbacks import UsageMetadataCallbackHandler
from langchain_core.rate_limiters import InMemoryRateLimiter

from aie.models import chat

# [snip:limits]
limiter = InMemoryRateLimiter(requests_per_second=1, check_every_n_seconds=0.1, max_bucket_size=4)
model = chat("fast", rate_limiter=limiter, timeout=60)

usage = UsageMetadataCallbackHandler()
for q in ("What is CVSS?", "What is EPSS?", "What is KEV?"):
    model.invoke(q, config={"callbacks": [usage]})
print(usage.usage_metadata)   # totals per model name
# [/snip]
