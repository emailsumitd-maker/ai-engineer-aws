import pytest

from aie.chunking import chunk_document, split_text, stats

TEXT = ("First paragraph about persistence. It has two sentences.\n\n"
        "Second paragraph about scripts and logs. It also has two sentences.\n\n"
        "Third paragraph closes the note with advice for defenders.")


def test_short_text_is_one_chunk():
    assert split_text("hello world", size=100, overlap=10) == [(0, "hello world")]


def test_chunks_respect_size_and_cover_everything():
    pieces = split_text(TEXT, size=70, overlap=15)
    assert all(len(p) <= 70 for _, p in pieces)
    joined = " ".join(p for _, p in pieces)
    for word in ("persistence", "scripts", "defenders"):
        assert word in joined


def test_prefers_paragraph_breaks():
    pieces = split_text(TEXT, size=70, overlap=0)
    assert pieces[0][1].endswith("two sentences.")


def test_overlap_repeats_text():
    a, b = split_text("word " * 60, size=100, overlap=30)[:2]
    assert a[1][-20:].split()[-1] in b[1]
    assert b[0] < a[0] + len(a[1])


def test_offsets_point_into_the_original():
    for start, piece in split_text(TEXT, size=70, overlap=15):
        assert TEXT[start:].startswith(piece[:20])


def test_always_terminates_even_with_no_spaces():
    pieces = split_text("x" * 1000, size=100, overlap=99)
    assert pieces[-1][0] >= 900


@pytest.mark.parametrize("size,overlap", [(0, 0), (10, 10), (10, -1)])
def test_bad_settings_are_refused(size, overlap):
    with pytest.raises(ValueError):
        split_text("abc", size, overlap)


def test_chunks_carry_ids_and_metadata():
    chunks = chunk_document("SYN-001", TEXT, {"tactic": "persistence"}, size=70, overlap=15)
    assert chunks[0].id == "SYN-001#0" and chunks[1].id == "SYN-001#1"
    assert all(c.metadata["tactic"] == "persistence" and c.doc_id == "SYN-001" for c in chunks)
    assert stats(chunks)["chunks"] == len(chunks)


def test_sentences_kept_whole_counts_cut_sentences():
    from aie.chunking import sentences_kept_whole
    text = "One short sentence. " + "Another sentence that is somewhat longer than the first one. " * 3
    tiny = sentences_kept_whole([text], size=20, overlap=0)
    big = sentences_kept_whole([text], size=400, overlap=0)
    assert big["share"] == 1.0
    assert tiny["share"] < 1.0
    assert tiny["sentences"] == big["sentences"]
