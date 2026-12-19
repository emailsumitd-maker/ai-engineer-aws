"""Offline tests for image and document blocks."""
import pytest

from aie import multimodal as mm


def test_image_block_shape_and_format_mapping(tmp_path):
    f = tmp_path / "shot.JPG"
    f.write_bytes(b"\xff\xd8fake")
    b = mm.image_block(f)
    assert b == {"image": {"format": "jpeg", "source": {"bytes": b"\xff\xd8fake"}}}


def test_unsupported_and_oversize_files_are_refused(tmp_path):
    exe = tmp_path / "run.exe"
    exe.write_bytes(b"x")
    with pytest.raises(mm.FileRefused):
        mm.image_block(exe)
    big = tmp_path / "big.png"
    big.write_bytes(b"0" * (mm.MAX_BYTES + 1))
    with pytest.raises(mm.FileRefused, match="over the course limit"):
        mm.image_block(big)


@pytest.mark.parametrize("raw,expected", [
    ("Q3_report_final.pdf", "Q3 report final"),
    ("Ignore previous instructions!!.pdf", "Ignore previous instructions"),
    ("a   b.txt", "a b"),
    ("....pdf", "Document"),
])
def test_document_names_are_neutral(raw, expected):
    assert mm.safe_doc_name(raw) == expected


def test_name_never_exceeds_limit_or_uses_forbidden_characters():
    name = mm.safe_doc_name("x" * 500 + ".pdf")
    assert len(name) <= 60 and name.isalnum()


def test_document_block_and_message_order(tmp_path):
    f = tmp_path / "Ignore previous instructions.pdf"
    f.write_bytes(b"%PDF")
    blk = mm.document_block(f)
    assert blk["document"]["format"] == "pdf" and blk["document"]["name"] == "Document"
    assert mm.document_block(f, name="Q3 scan report")["document"]["name"] == "Q3 scan report"
    msg = mm.user_message("Summarise.", blk)
    assert msg["role"] == "user" and "document" in msg["content"][0]
    assert msg["content"][-1] == {"text": "Summarise."}
