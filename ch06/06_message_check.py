"""Four tool conversations, checked before sending. Offline."""
from aie.converse_check import check_messages


def ask(text):
    return {"role": "user", "content": [{"text": text}]}


def call(*ids):
    uses = [{"toolUse": {"toolUseId": i, "name": "kev_lookup", "input": {}}} for i in ids]
    return {"role": "assistant", "content": uses}


def result(*ids):
    done = [{"toolResult": {"toolUseId": i, "content": [{"text": "ok"}]}} for i in ids]
    return {"role": "user", "content": done}


cases = {
    "one call, one result": [ask("triage"), call("t1"), result("t1")],
    "two calls, two result messages":
        [ask("triage"), call("t1", "t2"), result("t1"), result("t2")],
    "two calls, one result forgotten": [ask("triage"), call("t1", "t2"), result("t1")],
    "starts with the assistant": [call("t1"), result("t1")],
}
for name, messages in cases.items():
    print(f"{name}:")
    for p in check_messages(messages) or ["fine"]:
        print("   ", p)
