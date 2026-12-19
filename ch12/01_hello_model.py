"""First LangChain call on Bedrock: invoke, usage, streaming, batch."""
from aie.guard import BUDGET
from aie.models import chat

model = chat("fast")

reply = model.invoke("In one sentence, what is the CISA KEV catalogue?")
print(type(reply).__name__, "|", reply.content)
print("usage:", reply.usage_metadata)

print("\nstreaming: ", end="")
for piece in model.stream("Name three kinds of software vulnerability, comma separated."):
    print(piece.text, end="|", flush=True)

print("\n\nbatch of 3 (runs in parallel):")
answers = model.batch(["What is XSS?", "What is SQL injection?", "What is SSRF?"],
                      config={"max_concurrency": 3})
for a in answers:
    print(" -", a.content[:70].replace("\n", " "))
print("\n" + BUDGET.summary())
