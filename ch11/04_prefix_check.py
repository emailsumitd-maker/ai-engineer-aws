"""Why a cache never hits: three pairs of requests, compared. Offline."""
from aie.prefixcheck import first_difference

TOOLS = {"tools": [{"toolSpec": {"name": "kev_lookup"}}, {"toolSpec": {"name": "epss_lookup"}}]}
RULES = "You are a triage analyst. Rules: cite evidence. " * 40


def request(system_text, question, tools=TOOLS):
    return {"toolConfig": tools, "system": [{"text": system_text}],
            "messages": [{"role": "user", "content": [{"text": question}]}]}


base = request(RULES, "Triage CVE-2099-0001")
cases = {
    "only the question changes": request(RULES, "Triage CVE-2099-0002"),
    "time stamp inside the system prompt": request("Now: 2099-01-05 10:41. " + RULES,
                                                   "Triage CVE-2099-0001"),
    "tools listed in another order": request(RULES, "Triage CVE-2099-0001",
                                             {"tools": TOOLS["tools"][::-1]}),
}
for name, other in cases.items():
    d = first_difference(base, other)
    print(f"{name}:")
    if d["part"] == "messages":
        print("    same up to the question: cacheable")
    else:
        print(f"    differs early, in '{d['part']}' at character {d['at_char']}:")
        print("    nothing after that point is cached")
