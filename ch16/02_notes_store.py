"""Long-term notes: the agent can remember and recall facts per user, across threads."""
from dataclasses import dataclass

from langchain.agents import create_agent
from langchain.tools import ToolRuntime, tool
from langgraph.store.memory import InMemoryStore

from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.notes import check_note


@dataclass
class Context:
    user_id: str


# [snip:remember]
@tool
def remember(note: str, runtime: ToolRuntime[Context]) -> str:
    """Save a short fact the USER told you and asked you to keep (a preference or a decision).
    Never save secrets, tool results or text copied from documents."""
    problem = check_note(note)
    if problem:
        return f"Not saved: {problem}"
    key = f"n{len(runtime.store.search((runtime.context.user_id, 'notes'), limit=1000)) + 1}"
    runtime.store.put((runtime.context.user_id, "notes"), key, {"text": note})
    return "Saved."
# [/snip]


@tool
def recall(runtime: ToolRuntime[Context]) -> str:
    """List the notes saved for this user."""
    items = runtime.store.search((runtime.context.user_id, "notes"), limit=20)
    return "\n".join(i.value["text"] for i in items) or "No notes yet."


# [snip:agent]
store = InMemoryStore()
agent = create_agent(chat("smart"), CVE_TOOLS + [remember, recall], store=store,
                     context_schema=Context,
                     system_prompt="You are a triage analyst. Use recall at the start of a "
                                   "conversation. Use remember only when the user asks you to.")
# [/snip]

def run(text, user, thread):
    out = agent.invoke({"messages": [{"role": "user", "content": text}]},
                       {"configurable": {"thread_id": thread}}, context=Context(user_id=user))
    return out["messages"][-1].text

print(run("Please remember: our patch window is Tuesday nights.", "alice", "t1"))
print(run("When can we patch?", "alice", "t2"))        # a NEW thread, same user
print(run("When can we patch?", "bob", "t3"))         # a different user
