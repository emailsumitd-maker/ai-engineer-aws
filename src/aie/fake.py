"""A scripted stand-in for the Bedrock runtime client. For tests and offline demos only."""
import copy


def text_reply(text: str, tokens_in: int = 50, tokens_out: int = 20) -> dict:
    return {
        "output": {"message": {"role": "assistant", "content": [{"text": text}]}},
        "stopReason": "end_turn",
        "usage": {"inputTokens": tokens_in, "outputTokens": tokens_out,
                  "totalTokens": tokens_in + tokens_out},
        "metrics": {"latencyMs": 1},
    }


def tool_reply(*calls: tuple, tokens_in: int = 80, tokens_out: int = 30) -> dict:
    """Each call is (name, input_dict). Several calls make a parallel tool-use message."""
    blocks = [{"toolUse": {"toolUseId": f"tu-{i}", "name": n, "input": a}}
              for i, (n, a) in enumerate(calls)]
    return {
        "output": {"message": {"role": "assistant", "content": blocks}},
        "stopReason": "tool_use",
        "usage": {"inputTokens": tokens_in, "outputTokens": tokens_out,
                  "totalTokens": tokens_in + tokens_out},
        "metrics": {"latencyMs": 1},
    }


class FakeRuntime:
    """Returns the scripted replies in order and remembers every request it received."""

    def __init__(self, replies: list):
        self.replies = list(replies)
        self.requests = []

    def converse(self, **request):
        self.requests.append(copy.deepcopy(request))  # a real client would serialise it too
        if not self.replies:
            raise AssertionError("The script ran out of replies: the code made an extra call.")
        return self.replies.pop(0)
