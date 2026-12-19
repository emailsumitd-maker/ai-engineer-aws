"""Offline tests: stand-in clients check we send the right requests and read replies right."""
import io

from aie import aiservices as ai


class Stub:
    """Records the keyword arguments of whichever method is called, returns a canned reply."""

    def __init__(self, reply):
        self.reply, self.calls = reply, []

    def __getattr__(self, name):
        def call(**kw):
            self.calls.append((name, kw))
            return self.reply
        return call


def test_redaction_replaces_from_the_end_so_offsets_stay_valid():
    text = "Mail bob@example.com or call 555-0100 now"
    entities = [
        {"Type": "EMAIL", "Score": 0.99, "BeginOffset": 5, "EndOffset": 20},
        {"Type": "PHONE", "Score": 0.97, "BeginOffset": 29, "EndOffset": 37},
        {"Type": "NAME", "Score": 0.30, "BeginOffset": 0, "EndOffset": 4},   # below threshold
    ]
    stub = Stub({"Entities": entities})
    out, types = ai.redact_pii(text, client=stub)
    assert out == "Mail [EMAIL] or call [PHONE] now"
    assert types == ["EMAIL", "PHONE"]
    assert stub.calls[0][1]["LanguageCode"] == "en"


def test_textract_lines_ignore_words_and_pages():
    blocks = [{"BlockType": "PAGE"}, {"BlockType": "LINE", "Text": "CVE-2099-0001"},
              {"BlockType": "WORD", "Text": "CVE-2099-0001"}, {"BlockType": "LINE", "Text": "Critical"}]
    assert ai.document_lines(b"x", client=Stub({"Blocks": blocks})) == ["CVE-2099-0001", "Critical"]


def test_translate_polly_transcribe_rekognition_request_shapes():
    t = Stub({"TranslatedText": "bonjour"})
    assert ai.translate("hello", "fr", client=t) == "bonjour"
    assert t.calls[0][1] == {"Text": "hello", "SourceLanguageCode": "auto", "TargetLanguageCode": "fr"}
    p = Stub({"AudioStream": io.BytesIO(b"mp3bytes")})
    assert ai.speak("hi", client=p) == b"mp3bytes"
    assert p.calls[0][1]["OutputFormat"] == "mp3"
    s = Stub({})
    assert ai.start_transcription("job1", "s3://b/a.wav", client=s) == "job1"
    assert s.calls[0][1]["Media"] == {"MediaFileUri": "s3://b/a.wav"}
    r = Stub({"Labels": [{"Name": "Laptop", "Confidence": 98.765}]})
    assert ai.image_labels(b"x", client=r) == [("Laptop", 98.8)]


def test_choose_tool_defaults_to_an_llm_for_open_ended_work():
    assert ai.choose_tool("translate") == "Translate"
    assert ai.choose_tool("explain why this CVE matters").startswith("LLM")
