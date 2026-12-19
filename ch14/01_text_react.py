"""ReAct as plain text: the model writes steps, a regex finds the action. Scripted model."""
import re

from aie.cve_tools import kev_lookup, epss_lookup

TOOLS = {"kev_lookup": kev_lookup, "epss_lookup": epss_lookup}
# [snip:regex]
STEP = re.compile(r"Action:\s*(\w+)\s*\nAction Input:\s*(\S+)")
FINAL = re.compile(r"Final Answer:\s*(.+)", re.S)
# [/snip]


def run(model_outputs, question):
    transcript = f"Question: {question}\n"
    for output in model_outputs:                 # each item stands for one model reply
        print("MODEL  >", output.replace("\n", " | "))
        transcript += output + "\n"
        if m := FINAL.search(output):
            return m.group(1).strip(), transcript
        step = STEP.search(output)
        if not step:
            return "PARSE FAILURE: the model did not follow the format.", transcript
        name, arg = step.groups()
        if name not in TOOLS:
            return f"PARSE FAILURE: unknown tool '{name}'.", transcript
        observation = TOOLS[name](arg)
        print("TOOL   >", observation)
        transcript += f"Observation: {observation}\n"
    return "STOPPED: ran out of scripted replies.", transcript


good = [
    "Thought: I should check whether it is exploited.\nAction: kev_lookup\n"
    "Action Input: CVE-2099-0001",
    "Thought: Now the likelihood.\nAction: epss_lookup\nAction Input: CVE-2099-0001",
    "Thought: I have both facts.\nFinal Answer: Urgent. In KEV and EPSS is 0.97.",
]
answer, text = run(good, "Should we patch CVE-2099-0001?")
print("\nANSWER :", answer)
print("prompt size grows each step:", len(text), "characters at the end\n")

print("--- the same loop when the model drifts from the format ---")
drift = ["I think I should look it up with the KEV tool for CVE-2099-0001."]
print("ANSWER :", run(drift, "Should we patch CVE-2099-0001?")[0])
