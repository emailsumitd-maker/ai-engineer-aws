"""Remove personal data with Comprehend, THEN ask a model about the cleaned text.

Needs: Comprehend access (comprehend:DetectPiiEntities) and Bedrock. Usage: uv run python ch10/01_redact_then_ask.py
"""
from aie import llm
from aie.aiservices import redact_pii

REPORT = ("Ticket from Priya Nair (priya.nair@example.com, +1 555 0100): the VPN gateway at "
          "10.20.30.40 was exploited on 2026-12-02; please advise on patch priority.")

clean, types = redact_pii(REPORT)
print("found:", types)
print("sent to the model:", clean)
reply = llm.converse([llm.user("Summarise this ticket in one sentence:\n" + clean)],
                     label="redacted summary", max_tokens=150)
print("model:", llm.text_of(reply))
