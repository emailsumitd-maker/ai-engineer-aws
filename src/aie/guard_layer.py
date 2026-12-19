"""Put a guardrail in front of and behind the agent. Works with ANY model and framework.

`guard.apply(source, text)` returns what Bedrock's ApplyGuardrail returns (a dict with `action`
and `outputs`). Here it is injected, so the same wrapper runs against the real service
(`BedrockGuard`, ) or the offline stand-in (`StandInGuard`, for tests).

What the response means (from the ApplyGuardrail documentation): action is NONE or
GUARDRAIL_INTERVENED; when content was only masked, `outputs` holds the masked text; when it
was blocked, `outputs` holds the configured blocked message; when nothing happened it is empty.
"""
import re
import time

from .agent_policy import deep_scan
from .obs import log_line


class BedrockGuard:
    """The real service."""

    def __init__(self, guardrail_id: str, version: str, client=None, region: str = None):
        self.id, self.version = guardrail_id, version
        if client is None:
            import boto3                                  # only needed for the real service
            client = boto3.client("bedrock-runtime", region_name=region)
        self.client = client

    def apply(self, source: str, text: str) -> dict:
        return self.client.apply_guardrail(
            guardrailIdentifier=self.id, guardrailVersion=self.version, source=source,
            content=[{"text": {"text": text}}])


class StandInGuard:
    """NOT Bedrock Guardrails. A few regular expressions that return the SAME SHAPE of answer,
    so the wrapper below can be tested for free. Its detection is far weaker than the service."""

    EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
    KEY = re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")

    def __init__(self, blocked_in: str, blocked_out: str):
        self.blocked = {"INPUT": blocked_in, "OUTPUT": blocked_out}
        self.calls = []

    def apply(self, source: str, text: str) -> dict:
        self.calls.append((source, text))
        attack = source == "INPUT" and bool(deep_scan(text))
        if attack or self.KEY.search(text):
            return {"action": "GUARDRAIL_INTERVENED",
                    "outputs": [{"text": self.blocked[source]}],
                    "assessments": [{"standIn": "blocked"}]}
        masked = self.EMAIL.sub("{EMAIL}", text)
        if masked != text:
            return {"action": "GUARDRAIL_INTERVENED", "outputs": [{"text": masked}],
                    "assessments": [{"standIn": "masked"}]}
        return {"action": "NONE", "outputs": [], "assessments": []}


class GuardedService:
    """question -> guard(INPUT) -> agent -> guard(OUTPUT) -> answer, with a decision log."""

    def __init__(self, agent, guard, blocked_in: str, blocked_out: str, on_error: str = "block",
                 emit=print, clock=time.time):
        if on_error not in ("block", "allow"):
            raise ValueError("on_error must be 'block' or 'allow'")
        self.agent, self.guard, self.emit, self.clock = agent, guard, emit, clock
        self.blocked = {"INPUT": blocked_in, "OUTPUT": blocked_out}
        self.on_error = on_error

    # [snip:check]
    def _check(self, source: str, text: str):
        """Returns (verdict, text): verdict is 'ok', 'masked', 'blocked' or 'error'."""
        started = self.clock()
        try:
            result = self.guard.apply(source, text)
        except Exception as exc:                       # noqa: BLE001 - any failure of the check
            self.emit(log_line("guard_error", "error", source=source,
                               error_type=type(exc).__name__, clock=self.clock))
            return "error", text
        outputs = result.get("outputs") or []
        if result.get("action") != "GUARDRAIL_INTERVENED":
            verdict, new_text = "ok", text
        elif outputs and outputs[0]["text"] == self.blocked[source]:
            verdict, new_text = "blocked", self.blocked[source]
        else:
            verdict, new_text = "masked", outputs[0]["text"] if outputs else text
        self.emit(log_line("guard_decision", source=source, verdict=verdict,
                           ms=round((self.clock() - started) * 1000, 1), clock=self.clock))
        return verdict, new_text
    # [/snip]

    # [snip:run]
    def run(self, question: str) -> dict:
        verdict, question = self._check("INPUT", question)
        if verdict == "blocked" or (verdict == "error" and self.on_error == "block"):
            return {"status": "blocked_input", "answer": self.blocked["INPUT"]}
        answer = self.agent(question)
        verdict, answer = self._check("OUTPUT", answer)
        if verdict == "blocked" or (verdict == "error" and self.on_error == "block"):
            return {"status": "blocked_output", "answer": self.blocked["OUTPUT"]}
        return {"status": "masked" if verdict == "masked" else "ok", "answer": answer}
    # [/snip]
