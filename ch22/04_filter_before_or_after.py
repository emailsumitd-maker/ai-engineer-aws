"""Filter before or after the search? Count what comes back. Offline, on the synthetic notes."""
from aie.filtersearch import post_filter_search, pre_filter_search
from aie.ragkit import build, load_cases

chunks, vec, _ = build()
cases = load_cases()
for flt in ({"classification": "internal"}, {"platform": "linux"}):
    n_allowed = sum(1 for c in chunks if all(c.metadata.get(k) == v for k, v in flt.items()))
    print(f"\nfilter {flt}: {n_allowed} of {len(chunks)} chunks are allowed; k = 3")
    post = [len(post_filter_search(vec, c["question"], 3, flt)) for c in cases]
    pre = [len(pre_filter_search(vec, c["question"], 3, flt)) for c in cases]
    print(f"  questions asked: {len(cases)}")
    print(f"  after-the-search filter: returned nothing for {post.count(0)}; "
          f"average {sum(post) / len(post):.2f} results")
    print(f"  before-the-search filter: returned nothing for {pre.count(0)}; "
          f"average {sum(pre) / len(pre):.2f} results")
