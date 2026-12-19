"""Thin wrapper around Bedrock Converse: budget, helpful errors, reply helpers."""
from . import config
from .guard import BUDGET


class ModelError(RuntimeError):
    """A model call failed. The message says what to try next."""


# [snip:hints]
HINTS = {
    "AccessDeniedException": (
        "Your identity may lack bedrock:InvokeModel, or the model is not enabled yet "
        "(first use can take a few minutes). See Chapter 2 (the table of common errors)."
    ),
    "ValidationException": (
        "Check the model ID and the request fields. Many models need an inference profile "
        "ID (prefix like us. or global.). Run: uv run python scripts/pick_models.py"
    ),
    "ResourceNotFoundException": "That model is not available in this region.",
    "ThrottlingException": "Too many requests; retries ran out. Slow down or ask for a quota.",
    "ModelNotReadyException": "The model is still starting. Wait a minute and retry.",
}


def _explain(exc: Exception) -> str:
    err = getattr(exc, "response", {}).get("Error", {})
    code = err.get("Code", type(exc).__name__)
    hint = HINTS.get(code, "See the AWS error message below.")
    return f"{code}: {hint}\n  AWS said: {err.get('Message', exc)}"
# [/snip]


def _runtime():
    from . import aws  # imported here so offline tests do not need boto3

    return aws.client("bedrock-runtime")


def user(text: str) -> dict:
    return {"role": "user", "content": [{"text": text}]}


def text_of(reply: dict) -> str:
    """All text blocks of the assistant message, joined."""
    blocks = reply["output"]["message"]["content"]
    return "".join(b["text"] for b in blocks if "text" in b)


def tool_uses(reply: dict) -> list:
    """The toolUse blocks of the assistant message (empty list if none)."""
    blocks = reply["output"]["message"]["content"]
    return [b["toolUse"] for b in blocks if "toolUse" in b]


def _args(messages, system, model, tier, max_tokens, temperature, tools, tool_choice, extra):
    args = {
        "modelId": model or config.model_id(tier),
        "messages": messages,
        "inferenceConfig": {"maxTokens": max_tokens, "temperature": temperature},
    }
    if system:  # a string becomes one text block; a list of blocks (e.g. with a cachePoint) is kept
        args["system"] = [{"text": system}] if isinstance(system, str) else system
    if tools:
        args["toolConfig"] = {"tools": tools}
        if tool_choice:
            args["toolConfig"]["toolChoice"] = tool_choice
    if extra:
        args["additionalModelRequestFields"] = extra
    return args


def converse(messages, *, system="", tier="fast", model=None, max_tokens=800,
             temperature=0.0, tools=None, tool_choice=None, extra=None,
             runtime=None, label="converse") -> dict:
    """One Converse call with budget checks. Returns the raw reply dict."""
    args = _args(messages, system, model, tier, max_tokens, temperature,
                 tools, tool_choice, extra)
    BUDGET.before_call()
    try:
        reply = (runtime or _runtime()).converse(**args)
    except Exception as exc:  # noqa: BLE001 - re-raised with a clearer message
        raise ModelError(_explain(exc)) from exc
    use = reply.get("usage", {})
    BUDGET.after_call(use.get("inputTokens", 0), use.get("outputTokens", 0), label)
    return reply


def stream(messages, *, system="", tier="fast", model=None, max_tokens=800,
           temperature=0.0, runtime=None, label="stream"):
    """Yield text pieces as they arrive. The budget is updated when the stream ends."""
    args = _args(messages, system, model, tier, max_tokens, temperature, None, None, None)
    BUDGET.before_call()
    try:
        response = (runtime or _runtime()).converse_stream(**args)
        usage = {}
        for event in response["stream"]:
            delta = event.get("contentBlockDelta", {}).get("delta", {})
            if "text" in delta:
                yield delta["text"]
            if "metadata" in event:
                usage = event["metadata"].get("usage", {})
    except Exception as exc:  # noqa: BLE001
        raise ModelError(_explain(exc)) from exc
    BUDGET.after_call(usage.get("inputTokens", 0), usage.get("outputTokens", 0), label)
