from types import SimpleNamespace as NS

from aie.vecstore import store_key, to_chunk, to_s3_filter


def test_keys_have_no_hash_sign():
    assert store_key("SYN-001#12") == "SYN-001-12"


def test_filters_convert_to_operator_form():
    assert to_s3_filter(None) is None and to_s3_filter({}) is None
    assert to_s3_filter({"platform": "linux"}) == {"platform": {"$eq": "linux"}}
    assert to_s3_filter({"platform": ["linux", "any"]}) == {"platform": {"$in": ["linux", "any"]}}
    two = to_s3_filter({"platform": "linux", "tactic": "persistence"})
    assert two == {"$and": [{"platform": {"$eq": "linux"}}, {"tactic": {"$eq": "persistence"}}]}


def test_document_converts_back_to_a_chunk_like_object():
    doc = NS(id="SYN-003-0", page_content="cron text",
             metadata={"doc_id": "SYN-003", "chunk_id": "SYN-003#0", "start": 0, "title": "t"})
    chunk = to_chunk(doc)
    assert chunk.doc_id == "SYN-003" and chunk.text == "cron text" and chunk.start == 0
