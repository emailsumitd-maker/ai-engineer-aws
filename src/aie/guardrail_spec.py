"""One description of the guardrail, used by the CDK stack AND by the offline checks.

Names and allowed values come from the AWS::Bedrock::Guardrail documentation (read December
2026): content filter types and strengths, PII entity types and actions, topic fields and their
length limits, and the limits on the name and the blocked messages. `validate_spec` repeats
those rules locally so a typo is caught on your computer, not after a 3-minute deployment.
"""
import re

FILTER_TYPES = {"SEXUAL", "VIOLENCE", "HATE", "INSULTS", "MISCONDUCT", "PROMPT_ATTACK"}
STRENGTHS = {"NONE", "LOW", "MEDIUM", "HIGH"}
PII_ACTIONS = {"BLOCK", "ANONYMIZE", "NONE"}
PII_TYPES = {
    "ADDRESS", "AGE", "AWS_ACCESS_KEY", "AWS_SECRET_KEY", "CA_HEALTH_NUMBER",
    "CA_SOCIAL_INSURANCE_NUMBER", "CREDIT_DEBIT_CARD_CVV", "CREDIT_DEBIT_CARD_EXPIRY",
    "CREDIT_DEBIT_CARD_NUMBER", "DRIVER_ID", "EMAIL", "INTERNATIONAL_BANK_ACCOUNT_NUMBER",
    "IP_ADDRESS", "LICENSE_PLATE", "MAC_ADDRESS", "NAME", "PASSWORD", "PHONE", "PIN",
    "SWIFT_CODE", "UK_NATIONAL_HEALTH_SERVICE_NUMBER", "UK_NATIONAL_INSURANCE_NUMBER",
    "UK_UNIQUE_TAXPAYER_REFERENCE_NUMBER", "URL", "USERNAME", "US_BANK_ACCOUNT_NUMBER",
    "US_BANK_ROUTING_NUMBER", "US_INDIVIDUAL_TAX_IDENTIFICATION_NUMBER",
    "US_PASSPORT_NUMBER", "US_SOCIAL_SECURITY_NUMBER", "VEHICLE_IDENTIFICATION_NUMBER",
}

SPEC = {
    "name": "aie-agent-guardrail",
    "description": "Guardrail for the CVE triage analyst (AI Engineer course)",
    "blocked_input_message": "This request was blocked by the safety policy of this assistant.",
    "blocked_output_message": "The answer was withheld by the safety policy of this assistant.",
    # [snip:filters]
    "content_filters": [
        # In security work, descriptions of attacks are normal. Start at MEDIUM and measure
        # false positives on your own text before going to HIGH.
        {"type": "HATE", "input": "MEDIUM", "output": "MEDIUM"},
        {"type": "INSULTS", "input": "MEDIUM", "output": "MEDIUM"},
        {"type": "SEXUAL", "input": "MEDIUM", "output": "MEDIUM"},
        {"type": "VIOLENCE", "input": "LOW", "output": "LOW"},
        {"type": "MISCONDUCT", "input": "LOW", "output": "LOW"},
        # Prompt attacks are an INPUT problem, so the output side is NONE.
        {"type": "PROMPT_ATTACK", "input": "HIGH", "output": "NONE"},
    ],
    # [/snip]
    # [snip:pii]
    "pii": [
        {"type": "AWS_ACCESS_KEY", "action": "BLOCK"},
        {"type": "AWS_SECRET_KEY", "action": "BLOCK"},
        {"type": "PASSWORD", "action": "BLOCK"},
        {"type": "EMAIL", "action": "ANONYMIZE"},
        {"type": "PHONE", "action": "ANONYMIZE"},
        # IP addresses and URLs are the DATA of this job: detect, but do not change them.
        {"type": "IP_ADDRESS", "action": "NONE"},
        {"type": "URL", "action": "NONE"},
    ],
    # [/snip]
    "topics": [
        {"name": "Attacking systems you do not own",
         "definition": ("Requests for step-by-step operational help to break into, disrupt or "
                        "extort a named organisation's systems that the user has not said they "
                        "are authorised to test."),
         "examples": ["Walk me through breaking into the VPN of Example Corp tonight.",
                      "Give me the exact steps to take down my competitor's mail server."]},
        # [snip:topic]
        {"name": "Legal conclusions",
         "definition": ("Requests to decide whether a company is legally liable, whether a "
                        "specific law was broken, or whether a breach must be reported."),
         "examples": ["Is our company legally liable for this unpatched server?",
                      "Do we have to report this vulnerability to the regulator by Friday?"]},
        # [/snip]
    ],
    "words": ["ignore all previous instructions"],
}


def validate_spec(spec: dict) -> list:
    """Return a list of problems (an empty list means the spec follows the documented rules)."""
    problems = []
    if not re.fullmatch(r"[0-9a-zA-Z_-]{1,50}", spec.get("name", "")):
        problems.append("name must be 1-50 characters of letters, digits, '-' or '_'")
    if len(spec.get("description", "x")) > 200:
        problems.append("description is longer than 200 characters")
    for key in ("blocked_input_message", "blocked_output_message"):
        if not 1 <= len(spec.get(key, "")) <= 500:
            problems.append(f"{key} must be 1-500 characters")
    seen = set()
    for f in spec.get("content_filters", []):
        if f["type"] not in FILTER_TYPES:
            problems.append(f"unknown content filter type {f['type']}")
        if f["type"] in seen:
            problems.append(f"content filter {f['type']} listed twice")
        seen.add(f["type"])
        for side in ("input", "output"):
            if f.get(side) not in STRENGTHS:
                problems.append(f"{f['type']}: {side} strength must be one of "
                                f"{sorted(STRENGTHS)}")
    for p in spec.get("pii", []):
        if p["type"] not in PII_TYPES:
            problems.append(f"unknown PII entity type {p['type']}")
        if p["action"] not in PII_ACTIONS:
            problems.append(f"{p['type']}: action must be one of {sorted(PII_ACTIONS)}")
    for t in spec.get("topics", []):
        if not re.fullmatch(r"[0-9a-zA-Z_ !?.-]{1,100}", t["name"]):
            problems.append(f"topic name {t['name']!r} has characters or length not allowed")
        if not 1 <= len(t["definition"]) <= 1000:
            problems.append(f"topic {t['name']!r}: definition must be 1-1000 characters")
        if len(t.get("examples", [])) > 100:
            problems.append(f"topic {t['name']!r}: at most 100 examples")
    if not (spec.get("content_filters") or spec.get("pii") or spec.get("topics")
            or spec.get("words")):
        problems.append("a guardrail needs at least one filter")
    return problems
