"""A scripted chat model that works with create_agent (which calls bind_tools)."""
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


# [snip:fake]
class FakeToolModel(GenericFakeChatModel):
    """Plays back the AIMessages you give it, in order."""

    def bind_tools(self, tools, **kwargs):  # create_agent binds tools; the script ignores them
        return self
# [/snip]


def ask(name: str, args: dict, call_id: str = "call_1") -> AIMessage:
    return AIMessage(content="", tool_calls=[
        {"name": name, "args": args, "id": call_id, "type": "tool_call"}])
