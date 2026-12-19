"""The part of an AgentCore Runtime entrypoint that is worth testing: payload in, dict out.

The Runtime hands your function the request body as a dict. Keep the logic here, in plain
Python with the agent passed in, and keep the file that imports `bedrock_agentcore` to a few
lines. Then every rule below can be tested without AWS.
"""
MAX_PROMPT_CHARS = 4000


# [snip:handler]
def make_invoke(run_agent):
    """run_agent(prompt: str, session_id: str) -> str. Returns invoke(payload) -> dict."""

    def invoke(payload: dict) -> dict:
        prompt = payload.get("prompt") if isinstance(payload, dict) else None
        if not isinstance(prompt, str) or not prompt.strip():
            return {"error": "bad_request", "message": 'send {"prompt": "<text>"}'}
        if len(prompt) > MAX_PROMPT_CHARS:
            return {"error": "bad_request",
                    "message": f"prompt longer than {MAX_PROMPT_CHARS} characters"}
        session_id = str(payload.get("session_id") or "default")
        try:
            answer = run_agent(prompt.strip(), session_id)
        except Exception as exc:                       # the caller gets a stable shape
            return {"error": "agent_failed", "message": type(exc).__name__}
        return {"answer": answer, "session_id": session_id}

    return invoke
# [/snip]
