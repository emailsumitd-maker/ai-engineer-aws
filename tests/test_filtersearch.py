from aie.filtersearch import post_filter_search, pre_filter_search
from aie.ragkit import build


def test_post_filter_can_return_fewer_than_k_and_pre_filter_does_not():
    chunks, vec, _ = build()
    flt = {"classification": "internal"}
    allowed = [c for c in chunks if c.metadata.get("classification") == "internal"]
    assert len(allowed) >= 2
    pre = pre_filter_search(vec, "how do attackers clear event logs", 3, flt)
    post = post_filter_search(vec, "how do attackers clear event logs", 3, flt)
    assert len(pre) == min(3, len(allowed))
    assert len(post) < len(pre)
    assert all(c.metadata["classification"] == "internal" for c, _ in pre + post)
