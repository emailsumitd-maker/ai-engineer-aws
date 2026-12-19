"""Thin, testable wrappers over the classic AWS AI services. Each takes a client so tests can
pass a stand-in; in real use the default client comes from aie.aws (retries and timeouts)."""


def _client(service: str, client=None):
    if client is not None:
        return client
    from . import aws

    return aws.client(service)


# [snip:redact]
def redact_pii(text: str, *, min_score: float = 0.8, client=None) -> tuple:
    """Replace personal data with [TYPE] markers BEFORE the text goes to a model.

    Returns (redacted_text, found_types). Comprehend reports character offsets, so we
    replace from the END of the text backwards and the earlier offsets stay valid.
    """
    found = _client("comprehend", client).detect_pii_entities(Text=text, LanguageCode="en")
    spans = [e for e in found["Entities"] if e["Score"] >= min_score]
    for e in sorted(spans, key=lambda e: e["BeginOffset"], reverse=True):
        text = text[: e["BeginOffset"]] + f"[{e['Type']}]" + text[e["EndOffset"]:]
    return text, sorted({e["Type"] for e in spans})
# [/snip]


def document_lines(data: bytes, *, client=None) -> list:
    """Text lines from ONE page image or single-page PDF (Textract synchronous call)."""
    reply = _client("textract", client).detect_document_text(Document={"Bytes": data})
    return [b["Text"] for b in reply["Blocks"] if b["BlockType"] == "LINE"]


def translate(text: str, target: str, source: str = "auto", *, client=None) -> str:
    reply = _client("translate", client).translate_text(
        Text=text, SourceLanguageCode=source, TargetLanguageCode=target)
    return reply["TranslatedText"]


def speak(text: str, *, voice: str = "Joanna", client=None) -> bytes:
    """MP3 audio for `text` (Polly). Pick a voice that suits the language of the text."""
    reply = _client("polly", client).synthesize_speech(
        Text=text, OutputFormat="mp3", VoiceId=voice, Engine="neural")
    return reply["AudioStream"].read()


def start_transcription(job: str, s3_uri: str, *, client=None) -> str:
    """Start an asynchronous transcription of an audio file already in S3. Returns the job name."""
    _client("transcribe", client).start_transcription_job(
        TranscriptionJobName=job, Media={"MediaFileUri": s3_uri}, IdentifyLanguage=True)
    return job


def image_labels(data: bytes, *, max_labels: int = 10, client=None) -> list:
    reply = _client("rekognition", client).detect_labels(
        Image={"Bytes": data}, MaxLabels=max_labels)
    return [(x["Name"], round(x["Confidence"], 1)) for x in reply["Labels"]]


# [snip:choose]
def choose_tool(task: str) -> str:
    """A first-pass rule for 'service or LLM?'. The point is the habit, not the table."""
    fixed = {
        "extract text from scanned page": "Textract",
        "find personal data": "Comprehend (PII detection)",
        "translate": "Translate",
        "transcribe audio": "Transcribe",
        "speak text": "Polly",
        "label objects in photo": "Rekognition",
    }
    return fixed.get(task, "LLM on Bedrock (open-ended, needs judgement or language reasoning)")
# [/snip]
