"""Learn chains with a scripted fake model: free, offline, identical every run."""
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

# [snip:chain]
prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "You are a vulnerability triage analyst. Be brief."),
        ("human", "Summarise this in one sentence:\n{text}"),
    ]
)
model = FakeListChatModel(responses=["(fake) A remote attacker can run code on the server."])
chain = prompt | model | StrOutputParser()

print(chain.invoke({"text": "An unauthenticated attacker can execute code via the admin API."}))
# [/snip]

# What flows between the pieces:
messages = prompt.invoke({"text": "example"})
print(type(messages).__name__, [type(m).__name__ for m in messages.to_messages()])
reply = model.invoke(messages)
print(type(reply).__name__, "->", reply.content)
