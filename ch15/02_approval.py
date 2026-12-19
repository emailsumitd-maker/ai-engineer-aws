"""The analyst may open a ticket, but only after a person approves, edits or rejects it."""
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from aie.lc_tools import CVE_TOOLS
from aie.models import chat
from aie.prompts import load_prompt
from aie.tickets import open_ticket


@tool
def create_ticket(cve_id: str, priority: str, note: str) -> dict:
    """Open a remediation ticket. priority is urgent, high, normal or low."""
    return open_ticket(cve_id, priority, note)


# [snip:hitl]
agent = create_agent(
    model=chat("smart"),
    tools=CVE_TOOLS + [create_ticket],
    system_prompt=load_prompt("analyst_system") + "\nIf the priority is urgent, open a ticket.",
    middleware=[HumanInTheLoopMiddleware(interrupt_on={
        "create_ticket": {"allowed_decisions": ["approve", "edit", "reject"]},
    })],
    checkpointer=InMemorySaver(),   # use a durable saver in production (Chapters 16, 27)
)
# [/snip]
config = {"configurable": {"thread_id": "triage-1"}}

result = agent.invoke(
    {"messages": [{"role": "user", "content": "Triage CVE-2099-0001 and act on it."}]},
    config=config, version="v2",
)
# [snip:resume]
while result.interrupts:
    request = result.interrupts[0].value["action_requests"][0]
    print("\nThe agent wants to run:", request["name"], request["args"])
    choice = input("approve / edit / reject ? ").strip().lower()
    if choice == "approve":
        decision = {"type": "approve"}
    elif choice == "edit":
        new_note = input("new note: ")
        decision = {"type": "edit", "edited_action": {
            "name": request["name"], "args": {**request["args"], "note": new_note}}}
    else:
        decision = {"type": "reject", "message": input("why (the model will read this): ")}
    result = agent.invoke(Command(resume={"decisions": [decision]}), config=config, version="v2")
# [/snip]

print("\nFINAL:", result.value["messages"][-1].text)
