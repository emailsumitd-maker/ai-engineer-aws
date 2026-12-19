"""Three ways to ask 'is this URL on a trusted site?', tried on tricky addresses. Offline."""
from aie.websearch import host_allowed

DOMAINS = ["docs.aws.amazon.com"]
urls = [
    "https://docs.aws.amazon.com/bedrock/converse",
    "https://DOCS.AWS.AMAZON.COM/bedrock",
    "https://eu.docs.aws.amazon.com/bedrock",
    "http://docs.aws.amazon.com:8080/page",
    "https://docs.aws.amazon.com.evil.example/x",
    "https://evil.example/docs.aws.amazon.com",
    "https://docs.aws.amazon.com@evil.example/x",
    "https://xdocs.aws.amazon.com/x",
    "javascript:alert(1)",
]
naive_in = lambda u: any(d in u for d in DOMAINS)
naive_start = lambda u: any(u.startswith("https://" + d) for d in DOMAINS)
print(f"{'url':<46} {'contains':>9} {'startswith':>11} {'host check':>11}")
for u in urls:
    print(f"{u:<46} {str(naive_in(u)):>9} {str(naive_start(u)):>11} {str(host_allowed(u, DOMAINS)):>11}")
