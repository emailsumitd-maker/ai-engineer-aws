"""The same redaction with a stand-in client, so you can see the mechanics with no AWS."""
from aie.aiservices import redact_pii


class Pretend:
    def detect_pii_entities(self, Text, LanguageCode):
        def span(word, kind):
            i = Text.index(word)
            return {"Type": kind, "Score": 0.99, "BeginOffset": i, "EndOffset": i + len(word)}
        return {"Entities": [span("Priya Nair", "NAME"), span("priya@example.com", "EMAIL")]}


text = "Ticket from Priya Nair (priya@example.com): please patch the gateway."
print(redact_pii(text, client=Pretend()))
